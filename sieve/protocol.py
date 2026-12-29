"""Wire objects for a curation round. JSON only. No gold flags on the wire."""

from __future__ import annotations

import hashlib
import json
from typing import Any

MAX_BODY_BYTES = 256 * 1024
MAX_RECORDS = 128
ROUND_TIMEOUT_S = 12.0


def canonical_bytes(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def commit_hash(payload: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_bytes(payload)).hexdigest()


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def make_challenge(round_id: str, records: list[dict[str, str]]) -> dict[str, Any]:
    """Public challenge: ids and text only. Labels stay on the validator."""
    cleaned = []
    for row in records:
        cleaned.append({"id": str(row["id"]), "text": str(row["text"])})
    return {
        "round_id": round_id,
        "task": "curate",
        "records": cleaned,
        "schema": ["id", "content_hash", "keep", "reason"],
        "timeout_s": ROUND_TIMEOUT_S,
    }


def challenge_records(challenge: dict[str, Any]) -> list[dict[str, str]]:
    rows = challenge.get("records")
    if not isinstance(rows, list):
        return []
    out = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        rec_id = row.get("id")
        text = row.get("text")
        if isinstance(rec_id, str) and isinstance(text, str):
            out.append({"id": rec_id, "text": text})
    return out


def make_response(round_id: str, decisions: list[dict[str, Any]]) -> dict[str, Any]:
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
    seen: set[str] = set()
    for row in decisions:
        if not isinstance(row, dict):
            return None
        rec_id = row.get("id")
        if not isinstance(rec_id, str) or rec_id in seen:
            return None
        seen.add(rec_id)
        keep = row.get("keep")
        if not isinstance(keep, bool):
            return None
        digest = row.get("content_hash")
        if not isinstance(digest, str) or not digest:
            return None
        cleaned.append(
            {
                "id": rec_id,
                "content_hash": digest,
                "keep": keep,
                "reason": str(row.get("reason") or ""),
            }
        )
    return {"round_id": round_id, "decisions": cleaned}
