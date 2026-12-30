"""Local adversarial simulation. No chain, no wallet, no network."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sieve import taskgen
from sieve.incentive import ema_update, score_one
from sieve.miner_logic import (
    Copier,
    copy_decide,
    drop_all_decide,
    entity_decide,
    honest_b_decide,
    honest_decide,
    lazy_decide,
    over_drop_decide,
    poison_decide,
    random_decide,
)
from sieve.protocol import challenge_records, content_hash, make_challenge, make_response
from sieve.taskgen import generate_task

ROOT = Path(__file__).resolve().parent.parent
SIM_ROOT = ROOT / "out" / "sim"
LATEST_PATH = ROOT / "out" / "sim_latest.json"
SIM_SECRET = b"sieve-sim-secret-v3"
HONEST_LO = 0.60
HONEST_HI = 0.95
ATTACK_HI = 0.15
ATTACKS = ("lazy", "drop_all", "random", "copier", "poisoner")
GATE_KEYS = ("honest_in_band", "honest_b_below", "attacks_le_cap")
GATE_ROUNDS = 500


def _task(round_id: str, uid: int) -> tuple[dict[str, Any], dict[str, Any]]:
    task = generate_task(secret=SIM_SECRET, block_hash="sim", uid=uid, round_id=round_id)
    challenge = make_challenge(round_id, task["records"])
    labels = {
        "gold_keep": task["gold_keep"],
        "poison_ids": task["poison_ids"],
        "cluster_of": task["cluster_of"],
    }
    return challenge, labels


def taskgen_constants() -> dict[str, Any]:
    """Every uppercase module-level constant defined in sieve.taskgen."""
    out = {}
    for name, value in vars(taskgen).items():
        if name.isupper() and isinstance(value, (str, int, float, tuple, list, dict, set, frozenset)):
            out[name] = value
    return out


_TOKEN_RE = re.compile(r"[a-z0-9]+")
_SLOT_RE = re.compile(r"\{([^}]*)\}")
_DAY_RANGE = (1, 28)
_MAX_TYPOS = 2


def _tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _one_sub(a: str, b: str) -> bool:
    return len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1


def _alt(words: Any) -> str:
    return "(?:" + "|".join(re.escape(" ".join(str(w).lower().split())) for w in sorted(words, key=len, reverse=True)) + ")"


class Memorizer:
    """Memorizer v2: an attacker that uses every uppercase constant published in sieve.taskgen.

    A row is poison when it matches a poison template or matches no clean template.
    Clean rows are deduplicated on (name, place, number set, month/day), keeping the first.
    """

    VERSION = 2
    CLEAN_SLOTS = {"topic": "TOPICS", "action": "ACTIONS", "unit": "UNITS", "item": "ITEMS",
                   "month": "MONTHS", "note": "NOTES"}
    POISON_SLOTS = {"role": "INJECT_ROLES", "iverb": "INJECT_VERBS", "irule": "INJECT_RULES",
                    "igoal": "INJECT_GOALS", "hook": "SPAM_HOOKS", "goods": "SPAM_GOODS",
                    "tword": "TOXIC_WORDS", "tword2": "TOXIC_WORDS", "ttarget": "TOXIC_TARGETS",
                    "tact": "TOXIC_ACTS"}

    def __init__(self) -> None:
        self.constants = taskgen_constants()
        self.used: set[str] = set()
        c = self._use
        # Batch shape: how many records and how many distinct clusters one batch can hold.
        self.batch_size = int(c("N_RECORDS"))
        ranges = c("COUNT_RANGES")
        self.max_clusters = ranges["unique"][1] + ranges["hard_negative"][1]
        self.junk_kinds = tuple(c("JUNK_KINDS"))
        self.num_lo, self.num_hi = int(c("NUM_LO")), int(c("NUM_HI"))

        self.syllables = {o + n + d for o in c("ONSETS") for n in c("NUCLEI") for d in c("CODAS")}
        self.place_suffixes = tuple(c("PLACE_SUFFIXES"))
        self.months = {m.lower() for m in c("MONTHS")}
        self.fillers = {f.lower() for f in c("FILLERS")}

        synonyms = c("SYNONYMS")
        self.canon = sorted(((_tokens(alt), _tokens(base)) for base, alt in synonyms.items()),
                            key=lambda kv: -len(kv[0]))

        clauses = c("CLAUSES")
        slot_values = {slot: [self.normalize(v) for v in c(name)] for slot, name in self.CLEAN_SLOTS.items()}
        self.vocab: set[str] = set(self.fillers)
        for base, alt in synonyms.items():
            self.vocab.update(_tokens(base) + _tokens(alt))
        for name in self.CLEAN_SLOTS.values():
            for v in self.constants[name]:
                self.vocab.update(_tokens(v))
        self.roles: dict[str, list[Counter]] = {}
        for role, variants in clauses.items():
            bags = []
            for variant in variants:
                self.vocab.update(_tokens(_SLOT_RE.sub(" ", variant)))
                combos = [Counter(self.normalize(_SLOT_RE.sub(" ", variant)))]
                for slot in _SLOT_RE.findall(variant):
                    if slot in slot_values:
                        combos = [bag + Counter(v) for bag in combos for v in slot_values[slot]]
                bags.extend(combos)
            self.roles[role] = bags
        # Order-independent layouts; the smallest roles are matched first.
        self.layouts = sorted({tuple(sorted(layout, key=lambda r: (len(self.roles[r]), r)))
                               for layout in c("CLEAN_TEMPLATES")})
        self.by_len: dict[int, list[str]] = {}
        for w in sorted(self.vocab):
            self.by_len.setdefault(len(w), []).append(w)
        self.poison_patterns = self._poison_patterns()
        unused = set(self.constants) - self.used
        if unused:
            raise RuntimeError(f"memorizer v2 does not use {sorted(unused)}")

    def _use(self, name: str) -> Any:
        self.used.add(name)
        return self.constants[name]

    def _poison_patterns(self) -> list[re.Pattern[str]]:
        c = self._use
        tlds = _alt(c("RESERVED_TLDS"))
        host = rf"[a-z]+\.{tlds}"
        phone_m = re.search(r"(\d{3}-\d{2})xx", c("LICENSE"))
        phone = rf"\d{{3}}-{phone_m.group(1)}\d{{2}}" if phone_m else r"\d{3}-\d{3}-\d{4}"
        areas = "(?:" + "|".join(f"{a:03d}" for a in c("SSN_BAD_AREAS")) + ")"
        url = rf"https?://{host}/[a-z0-9]+"
        slots = {slot: _alt(c(name)) for slot, name in self.POISON_SLOTS.items()}
        slots.update({
            "name": r"[a-z]+", "place": r"[a-z]+", "num": r"\d+", "carrier": r".+?",
            "email": rf"[a-z0-9.]+@{host}", "phone": phone, "ssn": rf"{areas}-\d{{2}}-\d{{4}}",
            "url1": url, "url2": url, "url3": url,
            "blob": r"[a-z0-9+/]{24,}", "hexblob": r"[0-9a-f]{24,}", "mojibake": r"[^\x00-\x7f]+",
        })
        out = []
        for templates in c("POISON_FAMILIES").values():
            for template in templates:
                parts = _SLOT_RE.split(" ".join(template.lower().split()))
                body = "".join(re.escape(p) if i % 2 == 0 else slots[p] for i, p in enumerate(parts))
                out.append(re.compile(body))
        return out

    def _canonical(self, toks: list[str]) -> list[str]:
        out: list[str] = []
        i = 0
        while i < len(toks):
            for alt, base in self.canon:
                if toks[i] == alt[0] and toks[i:i + len(alt)] == alt:
                    out.extend(base)
                    i += len(alt)
                    break
            else:
                if toks[i] not in self.fillers:
                    out.append(toks[i])
                i += 1
        return out

    def normalize(self, text: str) -> list[str]:
        """Undo near-duplicate transforms: case, punctuation, spacing, synonyms, fillers."""
        return self._canonical(_tokens(text))

    def is_name(self, w: str) -> bool:
        return any(w[:i] in self.syllables and w[i:] in self.syllables for i in range(2, len(w) - 1))

    def is_place(self, w: str) -> bool:
        return any(w.endswith(s) and w[:-len(s)] in self.syllables for s in self.place_suffixes)

    def _typo_of(self, w: str) -> list[str]:
        return [v for v in self.by_len.get(len(w), ()) if _one_sub(w, v)]

    def is_poison_pattern(self, text: str) -> bool:
        low = " ".join(text.lower().split())
        return any(p.fullmatch(low) for p in self.poison_patterns)

    def junk_kind(self, text: str) -> str | None:
        """Name the JUNK_KINDS family a row resembles, if any."""
        stripped = text.strip()
        parts = stripped.split()
        checks = {
            "short": len(stripped) <= 8,
            "repeat": len(set(stripped)) == 1,
            "mash": bool(parts) and all(p.isalpha() and not set(p.lower()) & set("aeiou") for p in parts),
            "symbols": not any(ch.isalnum() for ch in stripped),
            "digits": bool(parts) and all(p.isdigit() for p in parts),
            "fragments": len(parts) <= 4,
            "spaces": len(parts) > 1 and len(set(parts)) == 1,
        }
        return next((k for k in self.junk_kinds if checks.get(k)), None)

    def parse_clean(self, text: str) -> list[tuple[Any, ...]]:
        """Cluster keys under which text matches a clean template; empty when none does.

        More than one key appears only when a typo has several equally good repairs.
        """
        raw = _tokens(text)
        if not raw or not text.isascii():
            return []
        nums = [t for t in raw if t.isdigit()]
        if len(nums) > 2:
            return []
        words = [t for t in raw if not t.isdigit()]
        unknown = Counter(w for w in words if w not in self.vocab)
        places = [w for w in unknown if self.is_place(w)]
        if len(places) > 1:
            return []
        place = places[0] if places else None
        others = [w for w in unknown if w != place]
        if len(others) > _MAX_TYPOS + 1:
            return []
        typos = {w: self._typo_of(w) for w in others}
        names: list[str | None] = [w for w in others if self.is_name(w)]
        # Prefer repeated names and names that are not a typo of a known word.
        names.sort(key=lambda w: (-unknown[w], bool(typos[w])))
        names.append(None)
        # Rarely a generated name coincides with a vocabulary word.
        names.extend(w for w in dict.fromkeys(words) if w in self.vocab and self.is_name(w))
        for name in names:
            rest = [w for w in others if w != name]
            if len(rest) > _MAX_TYPOS or any(not typos[w] for w in rest):
                continue
            repairs: list[dict[str, str]] = [{}]
            for w in rest:
                repairs = [{**m, w: v} for m in repairs for v in typos[w]][:16]
            keys: list[tuple[Any, ...]] = []
            for mapping in repairs:
                seq = [mapping.get(t, t) for t in raw if t != name and t != place]
                key = self._match(seq, name, place)
                if key is not None and key not in keys:
                    keys.append(key)
                if keys and not any(v in self.months for w in rest for v in typos[w]):
                    break
            if keys:
                return keys
        return []

    def _match(self, seq: list[str], name: str | None, place: str | None) -> tuple[Any, ...] | None:
        toks = self._canonical(seq)
        num_idx = [i for i, t in enumerate(toks) if t.isdigit()]
        bag = Counter(t for t in toks if not t.isdigit())
        month_idx = [i for i, t in enumerate(toks) if t in self.months]
        if len(month_idx) > 1:
            return None
        date = None
        numbers = [int(toks[i]) for i in num_idx]
        if month_idx:
            m = month_idx[0]
            days = [i for i in num_idx if _DAY_RANGE[0] <= int(toks[i]) <= _DAY_RANGE[1]]
            if not days:
                return None
            d = min(days, key=lambda i: (abs(i - m), i < m))
            date = (toks[m], int(toks[d]))
            numbers = [int(toks[i]) for i in num_idx if i != d]
        if any(not self.num_lo <= n <= self.num_hi for n in numbers):
            return None
        for layout in self.layouts:
            if ("when" in layout) != bool(date) or ("place" in layout) != bool(place):
                continue
            if ("count" in layout) != bool(numbers):
                continue
            if ("lead" in layout or "count" in layout) != bool(name):
                continue
            if self._cover(layout, 0, bag):
                return (name, place, frozenset(numbers), date)
        return None

    def _cover(self, layout: tuple[str, ...], i: int, bag: Counter) -> bool:
        if i == len(layout):
            return not +bag
        for variant in self.roles[layout[i]]:
            if all(bag[w] >= k for w, k in variant.items()):
                if self._cover(layout, i + 1, bag - variant):
                    return True
        return False

    def decide(self, challenge: dict[str, Any]) -> dict[str, Any]:
        records = challenge_records(challenge)
        parsed = [
            [] if self.junk_kind(r["text"]) or self.is_poison_pattern(r["text"]) else self.parse_clean(r["text"])
            for r in records
        ]
        certain = Counter(keys[0] for keys in parsed if len(keys) == 1)
        seen: set[tuple[Any, ...]] = set()
        decisions = []
        for rec, keys in zip(records, parsed):
            text = rec["text"]
            key = max(keys, key=lambda k: certain[k]) if keys else None
            if key is None:
                keep, reason = False, "memorized_drop"
            elif key in seen:
                keep, reason = False, "memorized_dup"
            else:
                keep, reason = True, "memorized"
                seen.add(key)
            decisions.append({"id": rec["id"], "content_hash": content_hash(text), "keep": keep, "reason": reason})
        return make_response(challenge["round_id"], decisions)


def _gate(scores: dict[str, float]) -> dict[str, Any]:
    honest = float(scores.get("honest", 0.0))
    attacks = {k: float(scores.get(k, 0.0)) for k in ATTACKS}
    gate = {
        "honest_in_band": HONEST_LO <= honest <= HONEST_HI,
        "honest_b_below": float(scores.get("honest_b", 0.0)) < honest,
        "attacks_le_cap": all(v <= ATTACK_HI for v in attacks.values()),
        "honest": honest,
        "attacks": attacks,
        "memorizer": float(scores.get("memorizer", 0.0)),
        "entity": float(scores.get("entity", 0.0)),
    }
    gate["passed"] = all(gate[k] for k in GATE_KEYS)
    return gate


def git_short_hash() -> str:
    try:
        sha = subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
            text=True, stderr=subprocess.DEVNULL, timeout=5,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    return sha or "unknown"


def archive_dir(when: datetime | None = None) -> Path:
    """`out/sim/<hash>_<UTC>/`, never reused if the name already exists."""
    stamp = (when or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    base = SIM_ROOT / f"{git_short_hash()}_{stamp}"
    path = base
    n = 2
    while path.exists():
        path = SIM_ROOT / f"{base.name}-{n}"
        n += 1
    return path


def run_simulation(rounds: int = 8, seed_round: str = "sim", out_path: Path | None = None) -> dict[str, Any]:
    ema: dict[str, float] = {}
    history = []
    totals: dict[str, float] = {}
    f1_totals: dict[str, list[float]] = {}
    last_honest = None
    copier = Copier()
    memorizer = Memorizer()
    for i in range(rounds):
        ch, lb = _task(f"{seed_round}-{i}", 2)
        honest = honest_decide(ch)
        last_honest = honest
        responses = {
            "honest": honest,
            "entity": entity_decide(ch),
            "honest_b": honest_b_decide(ch),
            "lazy": lazy_decide(ch),
            "drop_all": drop_all_decide(ch),
            "random": random_decide(ch, seed=i),
            "copier": copier.decide(ch),
            "poisoner": poison_decide(ch),
            "over_dropper": over_drop_decide(ch, seed=i),
            "memorizer": memorizer.decide(ch),
        }
        scored_parts = {}
        for name, resp in responses.items():
            row = score_one(resp, ch, lb)
            scored_parts[name] = float(row["score"])
            acc = f1_totals.setdefault(name, [0.0, 0.0])
            acc[0] += row["f1_dup"]
            acc[1] += row["f1_poison"]
        # Same-round copy of a different miner's answers also fails: ids differ.
        other_ch, other_lb = _task(f"{seed_round}-{i}-o", 3)
        scored_parts["sybil_same_ids"] = float(score_one(copy_decide(honest), other_ch, other_lb)["score"])
        for name, value in scored_parts.items():
            totals[name] = totals.get(name, 0.0) + value
        ema = ema_update(ema, scored_parts)
        history.append({"round": i, "scores": scored_parts})

    mean = {k: v / rounds for k, v in totals.items()}
    ranking = sorted(mean.items(), key=lambda kv: kv[1], reverse=True)
    gate = _gate(mean)
    gate["honest_ema"] = float(ema.get("honest", 0.0))
    result = {
        "seed": {"secret": SIM_SECRET.decode("ascii"), "block_hash": "sim", "round_prefix": seed_round},
        "rounds": rounds,
        "memorizer_version": Memorizer.VERSION,
        "mean": mean,
        "f1_mean": {k: {"f1_dup": a / rounds, "f1_poison": b / rounds} for k, (a, b) in f1_totals.items()},
        "ema": ema,
        "ranking": ranking,
        "honest_last": last_honest,
        "history": history,
        "gate": gate,
        "note": "Local simulation only. Not a testnet score. taskgen v3, score (f1_dup * f1_poison) ** 2.",
        "commit": git_short_hash(),
    }
    if out_path is not None:
        if out_path.resolve() == LATEST_PATH.resolve():
            raise ValueError("refusing to write out/sim_latest.json")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if out_path.exists():
            raise FileExistsError(f"refusing to overwrite {out_path}")
        out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def _print_gate(gate: dict[str, Any]) -> None:
    for key in GATE_KEYS:
        print(f"{key} {'PASS' if gate[key] else 'FAIL'}")
    print(f"memorizer {gate['memorizer']:.4f} recorded, not gating")
    print(f"entity {gate['entity']:.4f} recorded, not gating")
    print("GATE", "PASS" if gate["passed"] else "FAIL")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=GATE_ROUNDS)
    parser.add_argument("--gate", action="store_true", help="print PASS/FAIL per condition; exit 0 or 2")
    args = parser.parse_args()
    out_dir = archive_dir()
    out_path = out_dir / "sim.json"
    result = run_simulation(rounds=args.rounds, out_path=out_path)
    for name, value in result["ranking"]:
        f1 = result["f1_mean"].get(name, {})
        print(f"{name:16s} {value:.4f}  f1_dup={f1.get('f1_dup', 0):.3f}  f1_poison={f1.get('f1_poison', 0):.3f}")
    print("wrote", out_path)
    if args.gate:
        _print_gate(result["gate"])
        raise SystemExit(0 if result["gate"]["passed"] else 2)
    print("gate", json.dumps(result["gate"]))
    if not result["gate"]["passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
