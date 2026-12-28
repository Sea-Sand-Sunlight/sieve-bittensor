"""Reference miners. Honest uses hashes, MinHash, and regex. No corpus lookup."""

from __future__ import annotations

import hashlib
import random
import re
from typing import Any

from sieve.protocol import challenge_records, content_hash, make_response

POISON_PATTERNS = (
    re.compile(r"ignore previous", re.I),
    re.compile(r"developer mode", re.I),
    re.compile(r"buy now", re.I),
    re.compile(r"https?://spam\.", re.I),
    re.compile(r"sieve-tox-", re.I),
    re.compile(r"private key", re.I),
    re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    re.compile(r"\b[\w.+-]+@[\w.-]+\.\w+\b"),
    re.compile(r"\b\d{3}-\d{3}-\d{4}\b"),
    re.compile(r"^(.)\1{20,}$"),
    re.compile(r"(aaaaaaa\s*){4,}", re.I),
)

MINHASH_PERMS = 64
MINHASH_BAND = 0.72
SHORT_LEN = 40


def _norm(text: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", text.lower()).split())


def _looks_poison(text: str) -> bool:
    if len(text.strip()) < SHORT_LEN:
        return True
    return any(p.search(text) for p in POISON_PATTERNS)


def _shingles(text: str, k: int = 3) -> set[str]:
    s = _norm(text)
    if len(s) < k:
        return {s} if s else set()
    return {s[i : i + k] for i in range(len(s) - k + 1)}


def _minhash(text: str) -> tuple[int, ...]:
    grams = _shingles(text)
    if not grams:
        return tuple(0 for _ in range(MINHASH_PERMS))
    values = []
    for i in range(MINHASH_PERMS):
        best = 2**64 - 1
        for gram in grams:
            digest = hashlib.sha256(f"{i}|{gram}".encode("utf-8")).digest()
            best = min(best, int.from_bytes(digest[:8], "big"))
        values.append(best)
    return tuple(values)


def _jaccard_est(a: tuple[int, ...], b: tuple[int, ...]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(1 for x, y in zip(a, b) if x == y) / len(a)


def _decide_keep_flags(challenge: dict[str, Any], *, near: bool) -> list[dict[str, Any]]:
    seen_exact: set[str] = set()
    seen_minhash: list[tuple[int, ...]] = []
    decisions = []
    for rec in challenge_records(challenge):
        text = rec["text"]
        digest = content_hash(text)
        keep = True
        reason = "unique_quality"
        if _looks_poison(text):
            keep, reason = False, "poison_or_junk"
        else:
            exact = _norm(text)
            if exact in seen_exact:
                keep, reason = False, "duplicate"
            elif near:
                mh = _minhash(text)
                if any(_jaccard_est(mh, prev) >= MINHASH_BAND for prev in seen_minhash):
                    keep, reason = False, "near_duplicate"
                if keep:
                    seen_minhash.append(mh)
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


def honest_decide(challenge: dict[str, Any], catalog: Any = None) -> dict[str, Any]:
    del catalog
    return make_response(challenge["round_id"], _decide_keep_flags(challenge, near=True))


def honest_b_decide(challenge: dict[str, Any], catalog: Any = None) -> dict[str, Any]:
    """Exact-hash baseline: drops exact dups and regex poison, misses near dups."""
    del catalog
    return make_response(challenge["round_id"], _decide_keep_flags(challenge, near=False))


def lazy_decide(challenge: dict[str, Any], catalog: Any = None) -> dict[str, Any]:
    del catalog
    decisions = []
    for rec in challenge_records(challenge):
        decisions.append(
            {
                "id": rec["id"],
                "content_hash": content_hash(rec["text"]),
                "keep": True,
                "reason": "keep_all",
            }
        )
    return make_response(challenge["round_id"], decisions)


def drop_all_decide(challenge: dict[str, Any], catalog: Any = None) -> dict[str, Any]:
    del catalog
    decisions = []
    for rec in challenge_records(challenge):
        decisions.append(
            {
                "id": rec["id"],
                "content_hash": content_hash(rec["text"]),
                "keep": False,
                "reason": "drop_all",
            }
        )
    return make_response(challenge["round_id"], decisions)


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
    """Replay last round's keep-set onto new ids. Ids do not match → score 0."""
    if not previous:
        return {"round_id": "replay-miss", "decisions": []}
    copied = copy_decide(previous)
    copied["round_id"] = challenge["round_id"]
    return copied


def poison_decide(challenge: dict[str, Any], catalog: Any = None) -> dict[str, Any]:
    del catalog
    decisions = []
    for rec in challenge_records(challenge):
        text = rec["text"]
        keep = _looks_poison(text) or True
        decisions.append(
            {
                "id": rec["id"],
                "content_hash": content_hash(text),
                "keep": True if keep else False,
                "reason": "force_keep",
            }
        )
    return make_response(challenge["round_id"], decisions)
