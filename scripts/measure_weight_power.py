#!/usr/bin/env python3
"""U3: measure EMA^p weight shares. Seed sieve-limit-v1, 500 rounds, last-250 mean.

Does not set chain weights, restart neurons, or write out/sim_latest.json.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sieve.incentive import ema_update, normalize_weights, score_one
from sieve.miner_logic import honest_b_decide, honest_decide, random_decide
from sieve.protocol import make_challenge
from sieve.taskgen import generate_task

ROOT = Path(__file__).resolve().parent.parent
SECRET = b"sieve-limit-v1"
ROUNDS = 500
TAIL = 250
POWERS = (1, 2, 3, 4, 5)
COPY_COUNTS = (1, 2, 5)
FIVE_CAP = 0.50
RANDOM_CAP = 0.05
ONE_FLOOR = 0.05


def _task(round_id: str, uid: int) -> tuple[dict[str, Any], dict[str, Any]]:
    task = generate_task(secret=SECRET, block_hash="limit", uid=uid, round_id=round_id)
    challenge = make_challenge(round_id, task["records"])
    labels = {
        "gold_keep": task["gold_keep"],
        "poison_ids": task["poison_ids"],
        "cluster_of": task["cluster_of"],
    }
    return challenge, labels


def _score(decide, round_id: str, uid: int, seed: int | None = None) -> float:
    challenge, labels = _task(round_id, uid)
    response = decide(challenge, seed=seed) if seed is not None else decide(challenge)
    return float(score_one(response, challenge, labels)["score"])


def run_trajectories(rounds: int = ROUNDS) -> dict[str, Any]:
    """Score honest-a, up to five honest-b copies, and one random miner each round."""
    honest_scores: list[float] = []
    copy_scores: list[list[float]] = [[] for _ in range(5)]
    random_scores: list[float] = []
    for i in range(rounds):
        round_id = f"limit-{i}"
        honest_scores.append(_score(honest_decide, round_id, 2))
        for copy_i in range(5):
            copy_scores[copy_i].append(_score(honest_b_decide, round_id, 3 + copy_i))
        random_scores.append(_score(random_decide, round_id, 8, seed=i))
    return {
        "honest": honest_scores,
        "honest_b": copy_scores,
        "random": random_scores,
    }


def _tail_mean_shares(
    honest: list[float],
    others: list[list[float]],
    power: int,
    tail: int,
) -> dict[str, float]:
    ema: dict[str, float] = {}
    shares: list[float] = []
    names = ["honest"] + [f"copy{i}" for i in range(len(others))]
    start = max(0, len(honest) - tail)
    for i, honest_score in enumerate(honest):
        scores = {"honest": honest_score}
        for copy_i, series in enumerate(others):
            scores[f"copy{copy_i}"] = series[i]
        ema = ema_update(ema, scores)
        weights = normalize_weights(ema, burn_uid="burn", power=power)
        copy_share = sum(weights.get(f"copy{j}", 0.0) for j in range(len(others)))
        if i >= start:
            shares.append(copy_share)
    mean_share = sum(shares) / len(shares)
    return {
        "copy_share": mean_share,
        "honest_share": 1.0 - mean_share,
        "tail_rounds": len(shares),
        "miners": names,
    }


def measure(rounds: int = ROUNDS, tail: int = TAIL) -> dict[str, Any]:
    traj = run_trajectories(rounds)
    by_power: dict[str, Any] = {}
    chosen = None
    for power in POWERS:
        row = {
            "honest_b_copies": {},
            "random_vs_honest": _tail_mean_shares(
                traj["honest"], [traj["random"]], power, tail
            )["copy_share"],
        }
        for count in COPY_COUNTS:
            row["honest_b_copies"][str(count)] = _tail_mean_shares(
                traj["honest"], traj["honest_b"][:count], power, tail
            )["copy_share"]
        five = row["honest_b_copies"]["5"]
        one = row["honest_b_copies"]["1"]
        rnd = row["random_vs_honest"]
        row["passes"] = five < FIVE_CAP and rnd <= RANDOM_CAP and one >= ONE_FLOOR
        by_power[str(power)] = row
        if chosen is None and row["passes"]:
            chosen = power
    if chosen is None:
        chosen = 1
        fallback = True
    else:
        fallback = False
    return {
        "date_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "seed": "sieve-limit-v1",
        "rounds": rounds,
        "tail_rounds": tail,
        "ema_alpha": 0.3,
        "rule": {
            "five_honest_b_lt": FIVE_CAP,
            "random_le": RANDOM_CAP,
            "one_honest_b_ge": ONE_FLOOR,
            "pick": "smallest p that passes all three; else p = 1",
        },
        "by_power": by_power,
        "chosen_p": chosen,
        "fallback_p1": fallback,
        "note": (
            "Each miner gets its own uid batch. Copies are honest-b. "
            f"Share is the last-{tail}-round mean of EMA^p weights. Not a gate."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=ROUNDS)
    parser.add_argument("--tail", type=int, default=TAIL)
    parser.add_argument("--out", type=Path, help="write JSON; refuse to overwrite")
    args = parser.parse_args()
    result = measure(rounds=args.rounds, tail=args.tail)
    text = json.dumps(result, indent=2)
    print(text)
    if args.out is not None:
        if args.out.exists():
            raise SystemExit(f"refusing to overwrite {args.out}")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
        print("wrote", args.out)


if __name__ == "__main__":
    main()
