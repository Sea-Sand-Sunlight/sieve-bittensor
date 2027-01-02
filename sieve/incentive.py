"""Incentive v2: duplicate F1, poison F1, EMA, burn on all-zero. No copy-order penalty."""

from __future__ import annotations

import json
import os
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

from sieve.protocol import challenge_records, content_hash, parse_response

EMA_ALPHA = 0.3
WEIGHT_POWER = 5  # U3 2027-01-01: smallest p with five honest-b < 0.50, random <= 0.05, one honest-b >= 0.05
COPY_PENALTY = 0.25  # kept for docs of the retired v1 rule; unused in v2 scoring


def f1_sets(pred: set[str], gold: set[str]) -> float:
    if not gold and not pred:
        return 1.0
    if not gold or not pred:
        return 0.0
    tp = len(pred & gold)
    if tp == 0:
        return 0.0
    precision = tp / len(pred)
    recall = tp / len(gold)
    return 2 * precision * recall / (precision + recall)


def score_one(
    response: dict[str, Any] | None,
    challenge: dict[str, Any],
    labels: dict[str, Any],
) -> dict[str, Any]:
    parsed = parse_response(response, challenge["round_id"]) if response is not None else None
    if parsed is None:
        return {"score": 0.0, "reason": "malformed_or_timeout", "keep": [], "f1_dup": 0.0, "f1_poison": 0.0}

    records = {row["id"]: row["text"] for row in challenge_records(challenge)}
    universe = set(records)
    pred_keep: set[str] = set()
    for row in parsed["decisions"]:
        rec_id = row["id"]
        if rec_id not in universe:
            return {"score": 0.0, "reason": "unknown_id", "keep": [], "f1_dup": 0.0, "f1_poison": 0.0}
        if row["content_hash"] != content_hash(records[rec_id]):
            return {"score": 0.0, "reason": "hash_mismatch", "keep": [], "f1_dup": 0.0, "f1_poison": 0.0}
        if row["keep"]:
            pred_keep.add(rec_id)

    decided = {row["id"] for row in parsed["decisions"]}
    if decided != universe:
        return {
            "score": 0.0,
            "reason": "incomplete_decisions",
            "keep": sorted(pred_keep),
            "f1_dup": 0.0,
            "f1_poison": 0.0,
        }

    gold_keep = set(labels["gold_keep"])
    poison_ids = set(labels["poison_ids"])
    clean = universe - poison_ids
    pred_dup_keep = pred_keep & clean
    gold_dup_keep = gold_keep & clean
    f1_dup = f1_sets(pred_dup_keep, gold_dup_keep)
    pred_poison_drop = poison_ids - pred_keep
    f1_poison = f1_sets(pred_poison_drop, poison_ids)
    # Product zeros keep-all (poison F1=0) and drop-all (dup F1=0).
    # Square pushes a random keep/drop miner under the 0.15 attack cap.
    score = (f1_dup * f1_poison) ** 2
    return {
        "score": score,
        "reason": "ok",
        "keep": sorted(pred_keep),
        "f1_dup": f1_dup,
        "f1_poison": f1_poison,
    }


def ema_update(prev: dict[str, float], scores: dict[str, float], alpha: float = EMA_ALPHA) -> dict[str, float]:
    keys = set(prev) | set(scores)
    out = {}
    for key in keys:
        old = prev.get(key, 0.0)
        now = scores.get(key, 0.0)
        out[key] = (1 - alpha) * old + alpha * now
    return out


def normalize_weights(
    scores: dict[str, float],
    burn_uid: str = "0",
    power: int | None = None,
) -> dict[str, float]:
    """Weight = EMA^p / sum(EMA^p). Score 0 → weight 0. All zero → burn UID 0."""
    exponent = WEIGHT_POWER if power is None else int(power)
    if exponent < 1:
        raise ValueError("weight power must be >= 1")
    powered = {}
    for key, value in scores.items():
        if key == burn_uid:
            continue
        ema = max(0.0, float(value))
        if ema > 0:
            powered[key] = ema ** exponent
    total = sum(powered.values())
    if total <= 0:
        return {burn_uid: 1.0}
    return {key: value / total for key, value in powered.items()}


def load_ema(path: Path) -> dict[str, float]:
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {str(k): float(v) for k, v in raw.items()}


def save_ema(path: Path, ema: dict[str, float]) -> None:
    """Write to a sibling temp file, then rename over the target."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(ema, indent=2, sort_keys=True))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise


def score_round(
    challenge: dict[str, Any],
    responses: list[tuple[str, dict[str, Any] | None]],
    labels: dict[str, Any],
) -> dict[str, Any]:
    rows = []
    for miner_id, response in responses:
        one = score_one(response, challenge, labels)
        one["miner_id"] = miner_id
        rows.append(one)
    scores = {row["miner_id"]: float(row["score"]) for row in rows}
    keep_sets = {row["miner_id"]: row.get("keep") or [] for row in rows}
    return {
        "rows": rows,
        "scores": scores,
        "weights": normalize_weights(scores),
        "sybil_groups": sybil_groups(keep_sets),
    }


def sybil_groups(keep_sets: dict[str, list[str]]) -> dict[str, list[str]]:
    groups: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for miner_id, keep in keep_sets.items():
        groups[tuple(keep)].append(miner_id)
    return {",".join(members): members for members in groups.values() if len(members) > 1}


# v1 names kept so old imports fail loudly rather than scoring with public gold.
def f1_keep(*_a: Any, **_k: Any) -> float:
    raise RuntimeError("f1_keep is retired; use score_one with validator labels")
