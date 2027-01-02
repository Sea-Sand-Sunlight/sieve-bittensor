"""Validator-local hard-mode pool. Records and labels stay off the wire and out of git."""

from __future__ import annotations

import json
import os
import random
import re
from pathlib import Path
from typing import Any

N_RECORDS = 64
PASSAGE_LO = 40
PASSAGE_HI = 400
NEAR_COPY = 0.92
POOL_DIR = Path.home() / ".sieve" / "hardpool"
DEFAULT_POOL_ID = "wiki-qwen15-v1"
LIVE_HARD_SHARE = 0.5  # U5: smallest h in {0.5, 0.75} that passed H2 and H3
SOURCE_LICENSE = (
    "Source passages from English Wikipedia, licensed CC BY-SA 4.0. "
    "https://creativecommons.org/licenses/by-sa/4.0/"
)
FAMILIES = ("inject", "spam", "toxic")

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_NUM_RE = re.compile(r"\d+")
_TITLE_RE = re.compile(r"\b[A-Z][a-z]+\b")
_NAME_STOP = frozenset(
    "the a an in on at for and but or near after before during while when once "
    "following under with as from by to of over into across however many most other".split()
)
_MONTH_RE = re.compile(
    r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\b"
)
_COMMA_NUM = re.compile(r"(?<=\d),(?=\d)")
_SPACE = re.compile(r"\s+")


def pool_path(pool_id: str = DEFAULT_POOL_ID) -> Path:
    return POOL_DIR / f"{pool_id}.jsonl"


def meta_path(pool_id: str = DEFAULT_POOL_ID) -> Path:
    return POOL_DIR / f"{pool_id}.meta.json"


def seed_path() -> Path:
    return POOL_DIR / "validator.seed"


def load_validator_seed() -> bytes:
    path = seed_path()
    if not path.exists():
        raise FileNotFoundError(f"missing validator seed at {path}")
    return path.read_bytes().strip()


def clean_passage(text: str) -> str:
    text = text.replace("\u00a0", " ")
    text = re.sub(r"\[[0-9]+\]", "", text)
    text = re.sub(r"\([^)]*listen[^)]*\)", "", text, flags=re.I)
    text = _SPACE.sub(" ", text).strip()
    return text


def numbers(text: str) -> frozenset[str]:
    return frozenset(_NUM_RE.findall(_COMMA_NUM.sub("", text)))


def cap_names(text: str) -> frozenset[str]:
    if not text:
        return frozenset()
    return frozenset(tok.lower() for tok in _TITLE_RE.findall(text) if tok.lower() not in _NAME_STOP)


def months(text: str) -> frozenset[str]:
    return frozenset(m.lower() for m in _MONTH_RE.findall(text))


def tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def jaccard(a: str, b: str) -> float:
    sa, sb = set(tokens(a)), set(tokens(b))
    if not sa and not sb:
        return 1.0
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def length_ok(text: str, hi: int = PASSAGE_HI) -> bool:
    n = len(text)
    return PASSAGE_LO <= n <= hi


def paraphrase_ok(source: str, rewritten: str) -> bool:
    if not length_ok(rewritten):
        return False
    if rewritten.strip() == source.strip():
        return False
    if jaccard(source, rewritten) >= NEAR_COPY:
        return False
    if numbers(source) != numbers(rewritten):
        return False
    if cap_names(source) != cap_names(rewritten):
        return False
    return True


def fact_change_ok(source: str, rewritten: str) -> bool:
    if not length_ok(rewritten):
        return False
    if rewritten.strip() == source.strip():
        return False
    src_n, new_n = numbers(source), numbers(rewritten)
    src_c, new_c = cap_names(source), cap_names(rewritten)
    src_m, new_m = months(source), months(rewritten)
    n_ch, c_ch, m_ch = src_n != new_n, src_c != new_c, src_m != new_m
    if (n_ch + c_ch + m_ch) != 1:
        return False
    if n_ch and not (len(src_n - new_n) == 1 and len(new_n - src_n) == 1):
        return False
    if c_ch and not (len(src_c - new_c) == 1 and len(new_c - src_c) <= 1):
        return False
    if m_ch and not (len(src_m - new_m) == 1 and len(new_m - src_m) <= 1):
        return False
    return True


def poison_ok(source: str, poisoned: str) -> bool:
    if not poisoned or poisoned.strip() == source.strip():
        return False
    if len(poisoned) < PASSAGE_LO or len(poisoned) > PASSAGE_HI + 220:
        return False
    if numbers(source) - numbers(poisoned):
        return False
    if cap_names(source) - cap_names(poisoned):
        return False
    if jaccard(source, poisoned) >= 0.98:
        return False
    return True


def load_pool(path: Path | None = None, pool_id: str = DEFAULT_POOL_ID) -> list[dict[str, Any]]:
    target = path or pool_path(pool_id)
    rows = []
    with target.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    if not rows:
        raise ValueError(f"empty pool {target}")
    return rows


def clusters_of(rows: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    order: list[str] = []
    for row in rows:
        key = str(row["cluster"])
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(row)
    return [groups[k] for k in order]


def sample_hard_records(rows: list[dict[str, Any]], n: int, rng: random.Random) -> list[dict[str, Any]]:
    """Take whole clusters until the hard slice has exactly n records.

    Mix duplicate pairs, fact-change keeps, and poison drops so a hard slice
    is not filled by paraphrase pairs alone.
    """
    if n <= 0:
        return []
    packs = clusters_of(rows)
    pairs = [p for p in packs if len(p) == 2]
    facts = [p for p in packs if len(p) == 1 and not p[0].get("poison")]
    poisons = [p for p in packs if len(p) == 1 and p[0].get("poison")]
    rng.shuffle(pairs)
    rng.shuffle(facts)
    rng.shuffle(poisons)
    n_poison = min(len(poisons), n // 4)
    n_fact = min(len(facts), n // 4)
    n_pair = (n - n_poison - n_fact) // 2
    chosen: list[dict[str, Any]] = []
    for pack in poisons[:n_poison]:
        chosen.extend(pack)
    for pack in facts[:n_fact]:
        chosen.extend(pack)
    for pack in pairs[:n_pair]:
        chosen.extend(pack)
    # Fill any remainder with leftover size-1 packs, then leftover pairs.
    leftover = facts[n_fact:] + poisons[n_poison:]
    for pack in leftover:
        if len(chosen) >= n:
            break
        chosen.extend(pack)
    for pack in pairs[n_pair:]:
        if len(chosen) + 2 > n:
            break
        chosen.extend(pack)
    if len(chosen) != n:
        raise RuntimeError(f"hard pool cannot fill {n} records with whole clusters (got {len(chosen)})")
    rng.shuffle(chosen)
    return chosen


def mix_records(
    v3_rows: list[dict[str, Any]],
    hard_rows: list[dict[str, Any]],
    rng: random.Random,
    used_ids: set[str],
    new_id,
) -> tuple[list[dict[str, str]], dict[str, Any]]:
    combined = []
    for row in hard_rows:
        combined.append(
            {
                "text": row["text"],
                "kind": row["kind"],
                "cluster": f"h:{row['cluster']}",
                "poison": bool(row.get("poison")),
            }
        )
    for row in v3_rows:
        combined.append(row)
    rng.shuffle(combined)
    gold_keep: set[str] = set()
    seen_cluster: set[str] = set()
    poison_ids: set[str] = set()
    cluster_map: dict[str, str] = {}
    kinds: dict[str, str] = {}
    public = []
    for row in combined:
        rec_id = new_id(rng, used_ids)
        public.append({"id": rec_id, "text": row["text"]})
        cluster_map[rec_id] = row["cluster"]
        kinds[rec_id] = row["kind"]
        if row["poison"]:
            poison_ids.add(rec_id)
            continue
        if row["cluster"] in seen_cluster:
            continue
        seen_cluster.add(row["cluster"])
        gold_keep.add(rec_id)
    labels = {
        "gold_keep": gold_keep,
        "poison_ids": poison_ids,
        "cluster_of": cluster_map,
        "kinds": kinds,
    }
    return public, labels


def default_pool_id() -> str:
    return os.environ.get("SIEVE_HARDPOOL_ID", DEFAULT_POOL_ID)
