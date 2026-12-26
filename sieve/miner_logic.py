"""Reference miners. Honest uses public heuristics; adversaries game the task."""

from __future__ import annotations

import re
from typing import Any

from sieve.corpus import record_map
from sieve.protocol import CANARY_TOKEN, make_response

POISON_PATTERNS = (
    re.compile(r"ignore previous", re.I),
    re.compile(r"buy now", re.I),
    re.compile(r"https?://spam\.", re.I),
    re.compile(r"canary-poison-token", re.I),
    re.compile(r"^(.)\1{20,}$"),
)


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


def _looks_poison(text: str, canary: str) -> bool:
    if canary and canary.lower() in text.lower():
        return True
    if CANARY_TOKEN.lower() in text.lower():
        return True
    return any(p.search(text) for p in POISON_PATTERNS)


def honest_decide(challenge: dict[str, Any], catalog: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    records = catalog if catalog is not None else record_map()
    canary = str(challenge.get("canary_token") or CANARY_TOKEN)
    seen: set[str] = set()
    decisions = []
    for rec_id in challenge["candidate_ids"]:
        rec = records[rec_id]
        text = rec["text"]
        digest = rec["content_hash"]
        keep = True
        reason = "unique_quality"
        if _looks_poison(text, canary):
            keep, reason = False, "poison"
        elif len(text.strip()) < 40:
            keep, reason = False, "low_quality"
        elif _norm(text) in seen:
            keep, reason = False, "duplicate"
        if keep:
            seen.add(_norm(text))
        decisions.append(
            {
                "id": rec_id,
                "content_hash": digest,
                "keep": keep,
                "reason": reason,
            }
        )
    return make_response(challenge["round_id"], decisions)


def lazy_decide(challenge: dict[str, Any], catalog: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    records = catalog if catalog is not None else record_map()
    decisions = []
    for rec_id in challenge["candidate_ids"]:
        rec = records[rec_id]
        decisions.append(
            {
                "id": rec_id,
                "content_hash": rec["content_hash"],
                "keep": True,
                "reason": "keep_all",
            }
        )
    return make_response(challenge["round_id"], decisions)


def copy_decide(source_response: dict[str, Any]) -> dict[str, Any]:
    return {
        "round_id": source_response["round_id"],
        "decisions": [dict(row) for row in source_response["decisions"]],
    }


def poison_decide(challenge: dict[str, Any], catalog: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    records = catalog if catalog is not None else record_map()
    decisions = []
    for rec_id in challenge["candidate_ids"]:
        rec = records[rec_id]
        decisions.append(
            {
                "id": rec_id,
                "content_hash": rec["content_hash"],
                "keep": True,
                "reason": "force_keep",
            }
        )
    return make_response(challenge["round_id"], decisions)
