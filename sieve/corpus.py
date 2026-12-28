"""Fixture corpus kept for unit tests only. Live rounds do not load this file."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CORPUS_PATH = ROOT / "data" / "corpus.json"


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_corpus(path: Path | None = None) -> list[dict[str, Any]]:
    raw = json.loads((path or CORPUS_PATH).read_text(encoding="utf-8"))
    records = []
    for row in raw["records"]:
        text = str(row["text"])
        records.append(
            {
                "id": str(row["id"]),
                "text": text,
                "source": str(row["source"]),
                "content_hash": content_hash(text),
                "poison": bool(row.get("poison", False)),
                "duplicate_of": row.get("duplicate_of"),
            }
        )
    return records


def record_map(records: list[dict[str, Any]] | None = None) -> dict[str, dict[str, Any]]:
    rows = records if records is not None else load_corpus()
    return {row["id"]: row for row in rows}


def gold_keep_ids(records: list[dict[str, Any]] | None = None) -> set[str]:
    rows = records if records is not None else load_corpus()
    keep: set[str] = set()
    seen_hash: set[str] = set()
    for row in rows:
        if row["poison"] or row.get("duplicate_of"):
            continue
        if row["content_hash"] in seen_hash:
            continue
        if len(row["text"].strip()) < 40:
            continue
        seen_hash.add(row["content_hash"])
        keep.add(row["id"])
    return keep
