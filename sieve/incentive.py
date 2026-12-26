"""Incentive mechanism: delayed gold labels, canaries, copy penalty, EMA."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from sieve.corpus import gold_keep_ids, record_map
from sieve.protocol import CANARY_TOKEN, parse_response

COPY_PENALTY = 0.25
EMA_ALPHA = 0.3


def f1_keep(pred_keep: set[str], gold_keep: set[str], universe: set[str]) -> float:
    if not universe:
        return 0.0
    tp = len(pred_keep & gold_keep)
    fp = len(pred_keep - gold_keep)
    fn = len((gold_keep & universe) - pred_keep)
    if tp == 0:
        return 0.0
    precision = tp / (tp + fp)
    recall = tp / (tp + fn)
    return 2 * precision * recall / (precision + recall)


def score_one(
    response: dict[str, Any] | None,
    challenge: dict[str, Any],
    records: dict[str, dict[str, Any]] | None = None,
    gold_keep: set[str] | None = None,
) -> dict[str, Any]:
    catalog = records if records is not None else record_map()
    gold = gold_keep if gold_keep is not None else gold_keep_ids()
    parsed = parse_response(response, challenge["round_id"]) if response is not None else None
    if parsed is None:
        return {"score": 0.0, "reason": "malformed_or_timeout", "keep": []}

    universe = set(challenge["candidate_ids"])
    canary = str(challenge.get("canary_token") or CANARY_TOKEN)
    pred_keep: set[str] = set()
    for row in parsed["decisions"]:
        rec_id = row["id"]
        if rec_id not in universe:
            return {"score": 0.0, "reason": "unknown_id", "keep": []}
        rec = catalog.get(rec_id)
        if rec is None:
            return {"score": 0.0, "reason": "missing_record", "keep": []}
        if row["content_hash"] and row["content_hash"] != rec["content_hash"]:
            return {"score": 0.0, "reason": "hash_mismatch", "keep": []}
        if canary and canary in rec["text"] and row["keep"]:
            return {"score": 0.0, "reason": "canary_kept", "keep": []}
        if row["keep"]:
            pred_keep.add(rec_id)

    decided = {row["id"] for row in parsed["decisions"]}
    if decided != universe:
        return {"score": 0.0, "reason": "incomplete_decisions", "keep": sorted(pred_keep)}

    score = f1_keep(pred_keep, gold, universe)
    return {"score": score, "reason": "ok", "keep": sorted(pred_keep)}


def apply_copy_penalty(
    scored: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """First unique keep-set keeps full score; later identical keep-sets are cut."""
    seen: dict[tuple[str, ...], int] = {}
    out = []
    for row in scored:
        key = tuple(row.get("keep") or [])
        item = dict(row)
        if item["score"] <= 0:
            out.append(item)
            continue
        if key in seen:
            item["score"] = item["score"] * COPY_PENALTY
            item["reason"] = "copy_of_earlier_keep_set"
        else:
            seen[key] = 1
        out.append(item)
    return out


def ema_update(prev: dict[str, float], scores: dict[str, float], alpha: float = EMA_ALPHA) -> dict[str, float]:
    keys = set(prev) | set(scores)
    out = {}
    for key in keys:
        old = prev.get(key, 0.0)
        now = scores.get(key, 0.0)
        out[key] = (1 - alpha) * old + alpha * now
    return out


def normalize_weights(scores: dict[str, float]) -> dict[str, float]:
    positive = {k: max(0.0, v) for k, v in scores.items()}
    total = sum(positive.values())
    if total <= 0:
        n = len(positive) or 1
        return {k: 1.0 / n for k in positive}
    return {k: v / total for k, v in positive.items()}


def score_round(
    challenge: dict[str, Any],
    responses_in_arrival_order: list[tuple[str, dict[str, Any] | None]],
) -> dict[str, Any]:
    raw = []
    for miner_id, response in responses_in_arrival_order:
        one = score_one(response, challenge)
        one["miner_id"] = miner_id
        raw.append(one)
    penalized = apply_copy_penalty(raw)
    scores = {row["miner_id"]: float(row["score"]) for row in penalized}
    return {
        "rows": penalized,
        "scores": scores,
        "weights": normalize_weights(scores),
    }


def originator_safe_sybil_groups(keep_sets: dict[str, list[str]]) -> dict[str, list[str]]:
    groups: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for miner_id, keep in keep_sets.items():
        groups[tuple(keep)].append(miner_id)
    return {",".join(members): members for members in groups.values() if len(members) > 1}
