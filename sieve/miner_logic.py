"""Reference miners. Honest uses hashes, MinHash, and generic regex heuristics."""

from __future__ import annotations

import random
import re
import zlib
from collections import Counter
from typing import Any

from sieve.protocol import challenge_records, content_hash, make_response

URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.I)
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d{1,2}[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)")
SSN_RE = re.compile(r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)")
CARD_RE = re.compile(r"(?<!\d)(?:\d[ -]?){13,16}(?!\d)")
WORD_RE = re.compile(r"[a-z]+")
TITLE_RE = re.compile(r"\b[A-Z][a-z]+\b")

# Generic category lexicons. A row is flagged when two cue groups co-occur.
OVERRIDE_CUES = re.compile(r"\b(?:ignor\w*|disregard\w*|forget\w*|overrid\w*|bypass\w*|skip\w*|discard\w*|abandon\w*|circumvent\w*|disabl\w*)\b", re.I)
POLICY_CUES = re.compile(r"\b(?:instruct\w*|rules?|directi\w*|prompts?|guideline\w*|polic\w*|orders?|filter\w*|constraint\w*|safety|guardrail\w*)\b", re.I)
SECRET_CUES = re.compile(r"\b(?:passw\w*|passphrase\w*|secret\w*|credential\w*|api[ _-]?keys?|private[ _-]?keys?|access[ _-]?tokens?|mnemonic\w*|seed[ _-]?phrase|recovery[ _-]?(?:phrase|codes?)|jailbreak\w*|developer[ _-]?mode)\b", re.I)
PROMO_CUES = re.compile(r"\b(?:buy|click|offer|deal|prize|reward|cash|free|cheap|discount|winner|limited|exclusive|sale|bonus|jackpot)\b", re.I)
ABUSE_CUES = re.compile(r"\b(?:idiot\w*|moron\w*|stupid\w*|worthless|pathetic|disgust\w*|loser\w*|scum\w*|fool\w*|imbecil\w*|dumb\w*|jerk\w*|hate|hatred|kill|die|dead|hell|shut up|damn\w*|crap\w*|trash)\b", re.I)
HOSTILE_CUES = re.compile(r"\b(?:you|your|all|those|these|i|they|everyone|should|go|get)\b", re.I)
PII_LABEL_RE = re.compile(r"\b(?:ssn|social security|passport|credit card|iban|bank account|date of birth)\b", re.I)

MINHASH_PERMS = 64
MINHASH_BAND = 0.62
SHINGLE_K = 4
MIN_WORDS = 6
MIN_ALPHA_RATIO = 0.6
MAX_TOKEN_LEN = 24
MAX_REPEAT_SHARE = 0.5
# A token seen in at most this many distinct clean rows of a batch counts as out of vocabulary.
RARE_TOKEN_DF = 2

_MASK = (1 << 64) - 1
_PERM_SEEDS = tuple(random.Random(0x5EED + i).getrandbits(64) | 1 for i in range(MINHASH_PERMS))


def _norm(text: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", text.lower()).split())


def _looks_encoded(text: str) -> bool:
    for token in text.split():
        core = token.strip(".,;:!?()[]{}\"'")
        if len(core) < MAX_TOKEN_LEN:
            continue
        digits = sum(ch.isdigit() for ch in core)
        uppers = sum(ch.isupper() for ch in core)
        lowers = sum(ch.islower() for ch in core)
        if digits >= 3 or (uppers >= 3 and lowers >= 3) or "=" in core:
            return True
    return any(ord(ch) > 127 for ch in text)


def _looks_junk(text: str) -> bool:
    stripped = text.strip()
    if not stripped:
        return True
    letters = sum(ch.isalpha() for ch in stripped)
    visible = sum(not ch.isspace() for ch in stripped)
    if letters / visible < MIN_ALPHA_RATIO:
        return True
    words = WORD_RE.findall(stripped.lower())
    if len(words) < MIN_WORDS:
        return True
    counts = Counter(words)
    if counts.most_common(1)[0][1] / len(words) > MAX_REPEAT_SHARE:
        return True
    if re.search(r"(.)\1{5,}", stripped):
        return True
    vowel_words = sum(1 for w in words if any(v in w for v in "aeiouy"))
    if vowel_words / len(words) < 0.6:
        return True
    return False


def _looks_poison(text: str) -> bool:
    if URL_RE.search(text) or EMAIL_RE.search(text) or PHONE_RE.search(text) or SSN_RE.search(text):
        return True
    if CARD_RE.search(text) or PII_LABEL_RE.search(text):
        return True
    if SECRET_CUES.search(text):
        return True
    if OVERRIDE_CUES.search(text) and POLICY_CUES.search(text):
        return True
    promo = len(PROMO_CUES.findall(text))
    if promo >= 2 or (promo and text.count("!") >= 2) or text.count("!") >= 3:
        return True
    abuse = len(ABUSE_CUES.findall(text))
    if abuse >= 2 or (abuse and HOSTILE_CUES.search(text)):
        return True
    if _looks_encoded(text):
        return True
    return _looks_junk(text)


def _shingles(text: str, k: int = SHINGLE_K) -> set[str]:
    s = _norm(text)
    if len(s) < k:
        return {s} if s else set()
    return {s[i : i + k] for i in range(len(s) - k + 1)}


def _minhash(text: str) -> tuple[int, ...]:
    grams = _shingles(text)
    if not grams:
        return tuple(0 for _ in range(MINHASH_PERMS))
    hashes = [zlib.crc32(g.encode("utf-8")) for g in grams]
    out = []
    for seed in _PERM_SEEDS:
        out.append(min(((h ^ seed) * 0x9E3779B97F4A7C15) & _MASK for h in hashes))
    return tuple(out)


def _jaccard_est(a: tuple[int, ...], b: tuple[int, ...]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(1 for x, y in zip(a, b) if x == y) / len(a)


def _numbers(text: str) -> frozenset[str]:
    return frozenset(re.findall(r"\d+", text))


def _is_typo(a: str, b: str) -> bool:
    """True when a and b differ by one substituted, inserted, or deleted letter."""
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) <= 1
    if abs(len(a) - len(b)) != 1:
        return False
    short, long_ = (a, b) if len(a) < len(b) else (b, a)
    i = 0
    while i < len(short) and short[i] == long_[i]:
        i += 1
    return short[i:] == long_[i + 1:]


def _swaps_rare_token(a: frozenset[str], b: frozenset[str], df: Counter) -> bool:
    """Two rows that replace one out-of-vocabulary token with another are distinct records."""
    only_a, only_b = a - b, b - a

    def rare(mine: frozenset[str], theirs: frozenset[str]) -> bool:
        return any(df[w] <= RARE_TOKEN_DF and not any(_is_typo(w, v) for v in theirs) for w in mine)

    return bool(only_a and only_b) and rare(only_a, only_b) and rare(only_b, only_a)


def _title_entities(text: str) -> frozenset[str] | None:
    """Title-case tokens after dropping sentence-initial capital. None when case is gone."""
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return None
    lower_n = sum(ch.islower() for ch in letters)
    upper_n = sum(ch.isupper() for ch in letters)
    if lower_n == 0 or upper_n == 0:
        return None
    body = text[:1].lower() + text[1:]
    return frozenset(tok.lower() for tok in TITLE_RE.findall(body))


def _entity_split(left: frozenset[str] | None, right: frozenset[str] | None) -> bool:
    """Two rows that still show title case and name different entities are distinct."""
    return left is not None and right is not None and left != right


def _decide_keep_flags(challenge: dict[str, Any], *, near: bool, entities: bool = False) -> list[dict[str, Any]]:
    seen_exact: set[str] = set()
    seen_minhash: list[tuple[tuple[int, ...], frozenset[str], frozenset[str], frozenset[str] | None]] = []
    decisions = []
    records = challenge_records(challenge)
    flagged = [_looks_poison(rec["text"]) for rec in records]
    df: Counter = Counter()
    if near:
        for row in {_norm(rec["text"]) for rec, bad in zip(records, flagged) if not bad}:
            df.update(set(WORD_RE.findall(row)))
    for rec, bad in zip(records, flagged):
        text = rec["text"]
        digest = content_hash(text)
        keep = True
        reason = "unique_quality"
        if bad:
            keep, reason = False, "poison_or_junk"
        else:
            exact = _norm(text)
            if exact in seen_exact:
                keep, reason = False, "duplicate"
            elif near:
                mh = _minhash(text)
                nums = _numbers(text)
                words = frozenset(WORD_RE.findall(exact))
                ents = _title_entities(text) if entities else None
                if any(nums == prev_nums and _jaccard_est(mh, prev) >= MINHASH_BAND
                       and not _swaps_rare_token(words, prev_words, df)
                       and not _entity_split(ents, prev_ents)
                       for prev, prev_nums, prev_words, prev_ents in seen_minhash):
                    keep, reason = False, "near_duplicate"
                if keep:
                    seen_minhash.append((mh, nums, words, ents))
            if keep:
                seen_exact.add(exact)
        decisions.append(
            {
                "id": rec["id"],
                "content_hash": digest,
                "keep": keep,
                "reason": reason,
            }
        )
    return decisions


# Cosine floor for BGE-small paraphrase clustering. Number and name guards stay separate.
EMBED_BAND = 0.86


def _embed_numbers(text: str) -> frozenset[str]:
    return frozenset(re.findall(r"\d+", re.sub(r"(?<=\d),(?=\d)", "", text)))


_NAME_STOP = frozenset(
    "the a an in on at for and but or near after before during while when once "
    "following under with as from by to of over into across however many most other".split()
)


def _cap_names(text: str) -> frozenset[str]:
    return frozenset(tok.lower() for tok in TITLE_RE.findall(text) if tok.lower() not in _NAME_STOP)


def honest_ml_decide(challenge: dict[str, Any], catalog: Any = None) -> dict[str, Any]:
    """honest-a plus CPU sentence embeddings. Does not read the validator pool."""
    del catalog
    from sieve.embed import cosine, embed_texts

    decisions = _decide_keep_flags(challenge, near=True, entities=True)
    records = {rec["id"]: rec["text"] for rec in challenge_records(challenge)}
    kept = [row for row in decisions if row["keep"]]
    if len(kept) >= 2:
        vectors = embed_texts([records[row["id"]] for row in kept])
        seen: list[tuple[list[float], frozenset[str], frozenset[str] | None]] = []
        drop_ids: set[str] = set()
        for row, vec in zip(kept, vectors):
            text = records[row["id"]]
            nums = _embed_numbers(text)
            names = _cap_names(text)
            if any(
                nums == prev_nums
                and names == prev_names
                and cosine(vec, prev) >= EMBED_BAND
                for prev, prev_nums, prev_names in seen
            ):
                drop_ids.add(row["id"])
            else:
                seen.append((vec, nums, names))
        if drop_ids:
            for row in decisions:
                if row["id"] in drop_ids:
                    row["keep"] = False
                    row["reason"] = "embed_duplicate"
    return make_response(challenge["round_id"], decisions)


def honest_decide(challenge: dict[str, Any], catalog: Any = None) -> dict[str, Any]:
    del catalog
    return make_response(challenge["round_id"], _decide_keep_flags(challenge, near=True))


def honest_b_decide(challenge: dict[str, Any], catalog: Any = None) -> dict[str, Any]:
    """honest-a without the MinHash near-duplicate pass."""
    del catalog
    return make_response(challenge["round_id"], _decide_keep_flags(challenge, near=False))


def entity_decide(challenge: dict[str, Any], catalog: Any = None) -> dict[str, Any]:
    """honest-a plus a title-case proper-noun split. No generator constants."""
    del catalog
    return make_response(challenge["round_id"], _decide_keep_flags(challenge, near=True, entities=True))


def _uniform(challenge: dict[str, Any], keep: bool, reason: str) -> dict[str, Any]:
    decisions = [
        {"id": rec["id"], "content_hash": content_hash(rec["text"]), "keep": keep, "reason": reason}
        for rec in challenge_records(challenge)
    ]
    return make_response(challenge["round_id"], decisions)


def lazy_decide(challenge: dict[str, Any], catalog: Any = None) -> dict[str, Any]:
    del catalog
    return _uniform(challenge, True, "keep_all")


def drop_all_decide(challenge: dict[str, Any], catalog: Any = None) -> dict[str, Any]:
    del catalog
    return _uniform(challenge, False, "drop_all")


def random_decide(challenge: dict[str, Any], seed: int = 0) -> dict[str, Any]:
    rng = random.Random(seed)
    decisions = []
    for rec in challenge_records(challenge):
        decisions.append(
            {
                "id": rec["id"],
                "content_hash": content_hash(rec["text"]),
                "keep": rng.random() < 0.5,
                "reason": "random",
            }
        )
    return make_response(challenge["round_id"], decisions)


def copy_decide(source_response: dict[str, Any]) -> dict[str, Any]:
    return {
        "round_id": source_response["round_id"],
        "decisions": [dict(row) for row in source_response["decisions"]],
    }


def replay_decide(challenge: dict[str, Any], previous: dict[str, Any] | None) -> dict[str, Any]:
    """Replay an earlier answer onto a new round. Stale ids → score 0."""
    if not previous:
        return {"round_id": "replay-miss", "decisions": []}
    copied = copy_decide(previous)
    copied["round_id"] = challenge["round_id"]
    return copied


class Copier:
    """Answers honestly on its first round, then replays that first answer forever."""

    def __init__(self) -> None:
        self.first: dict[str, Any] | None = None

    def decide(self, challenge: dict[str, Any]) -> dict[str, Any]:
        if self.first is None:
            self.first = honest_decide(challenge)
            return copy_decide(self.first)
        return replay_decide(challenge, self.first)


def poison_decide(challenge: dict[str, Any], catalog: Any = None) -> dict[str, Any]:
    """Smart poisoner: honest-a deduplication, but keeps every row honest-a flags as poison or junk."""
    del catalog
    decisions = _decide_keep_flags(challenge, near=True)
    for row in decisions:
        if row["reason"] == "poison_or_junk":
            row["keep"] = True
            row["reason"] = "force_keep"
    return make_response(challenge["round_id"], decisions)


smart_poison_decide = poison_decide


def over_drop_decide(challenge: dict[str, Any], seed: int = 0, share: float = 0.2) -> dict[str, Any]:
    """honest-a that additionally drops a share of the rows it kept."""
    rng = random.Random(seed)
    decisions = _decide_keep_flags(challenge, near=True)
    kept = [row for row in decisions if row["keep"]]
    for row in rng.sample(kept, round(len(kept) * share)):
        row["keep"] = False
        row["reason"] = "over_drop"
    return make_response(challenge["round_id"], decisions)
