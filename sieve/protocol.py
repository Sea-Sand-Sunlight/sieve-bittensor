"""Wire objects for a curation round. JSON only."""

from __future__ import annotations

import hashlib
import json
from typing import Any


CANARY_TOKEN = "CANARY-POISON-TOKEN"


def canonical_bytes(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def commit_hash(payload: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_bytes(payload)).hexdigest()


def make_challenge(
    round_id: str,
    candidate_ids: list[str],
    *,
    canary_token: str = CANARY_TOKEN,
) -> dict[str, Any]:
    return {
        "round_id": round_id,
        "task": "curate",
        "candidate_ids": list(candidate_ids),
        "canary_token": canary_token,
        "schema": ["id", "content_hash", "keep", "reason"],
    }


def make_response(
    round_id: str,
    decisions: list[dict[str, Any]],
) -> dict[str, Any]:
    return {"round_id": round_id, "decisions": decisions}


def parse_response(payload: Any, round_id: str) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        return None
    if payload.get("round_id") != round_id:
        return None
    decisions = payload.get("decisions")
    if not isinstance(decisions, list) or not decisions:
        return None
    cleaned = []
    for row in decisions:
        if not isinstance(row, dict):
            return None
        rec_id = row.get("id")
        if not isinstance(rec_id, str):
            return None
        cleaned.append(
            {
                "id": rec_id,
                "content_hash": str(row.get("content_hash") or ""),
                "keep": bool(row.get("keep")),
                "reason": str(row.get("reason") or ""),
            }
        )
    return {"round_id": round_id, "decisions": cleaned}
