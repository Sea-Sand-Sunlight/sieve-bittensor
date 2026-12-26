"""Local adversarial simulation. No chain, no wallet, no network."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sieve.corpus import load_corpus
from sieve.incentive import ema_update, score_round
from sieve.miner_logic import copy_decide, honest_decide, lazy_decide, poison_decide
from sieve.protocol import make_challenge

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "out" / "sim_latest.json"


def run_simulation(rounds: int = 8, seed_round: str = "sim") -> dict[str, Any]:
    records = load_corpus()
    candidate_ids = [row["id"] for row in records]
    ema: dict[str, float] = {}
    history = []
    last_honest = None
    for i in range(rounds):
        challenge = make_challenge(f"{seed_round}-{i}", candidate_ids)
        honest = honest_decide(challenge)
        last_honest = honest
        responses = [
            ("honest", honest),
            ("lazy", lazy_decide(challenge)),
            ("poisoner", poison_decide(challenge)),
            ("copier", copy_decide(honest)),
            ("sybil", copy_decide(honest)),
        ]
        scored = score_round(challenge, responses)
        ema = ema_update(ema, scored["scores"])
        history.append(
            {
                "round_id": challenge["round_id"],
                "scores": scored["scores"],
                "weights": scored["weights"],
                "reasons": {row["miner_id"]: row["reason"] for row in scored["rows"]},
            }
        )
    ranking = sorted(ema.items(), key=lambda kv: kv[1], reverse=True)
    result = {
        "rounds": rounds,
        "ema": ema,
        "ranking": ranking,
        "honest_last": last_honest,
        "history": history,
        "note": "Local simulation only. Not a testnet score.",
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main() -> None:
    result = run_simulation()
    print("ranking", result["ranking"])
    print("wrote", OUT_PATH)


if __name__ == "__main__":
    main()
