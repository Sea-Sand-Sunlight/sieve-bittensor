"""Local adversarial simulation. No chain, no wallet, no network."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sieve.incentive import ema_update, score_round
from sieve.miner_logic import (
    copy_decide,
    drop_all_decide,
    honest_b_decide,
    honest_decide,
    lazy_decide,
    poison_decide,
    random_decide,
    replay_decide,
)
from sieve.protocol import make_challenge
from sieve.taskgen import generate_task

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "out" / "sim_latest.json"
SIM_SECRET = b"sieve-sim-secret-v2"
HONEST_LO = 0.60
HONEST_HI = 0.95
ATTACK_HI = 0.15


def _task(round_id: str, uid: int) -> tuple[dict[str, Any], dict[str, Any]]:
    task = generate_task(secret=SIM_SECRET, block_hash="sim", uid=uid, round_id=round_id)
    challenge = make_challenge(round_id, task["records"])
    labels = {
        "gold_keep": task["gold_keep"],
        "poison_ids": task["poison_ids"],
        "cluster_of": task["cluster_of"],
    }
    return challenge, labels


def run_simulation(rounds: int = 8, seed_round: str = "sim") -> dict[str, Any]:
    ema: dict[str, float] = {}
    history = []
    last_honest = None
    prev_honest = None
    for i in range(rounds):
        honest_ch, honest_lb = _task(f"{seed_round}-{i}-h", 2)
        honest = honest_decide(honest_ch)
        last_honest = honest
        honest_b_ch, honest_b_lb = _task(f"{seed_round}-{i}-hb", 3)
        lazy_ch, lazy_lb = _task(f"{seed_round}-{i}-lz", 4)
        drop_ch, drop_lb = _task(f"{seed_round}-{i}-da", 5)
        rnd_ch, rnd_lb = _task(f"{seed_round}-{i}-rd", 6)
        copy_ch, copy_lb = _task(f"{seed_round}-{i}-cp", 7)
        poi_ch, poi_lb = _task(f"{seed_round}-{i}-pz", 8)

        scored_parts = {
            "honest": score_round(honest_ch, [("honest", honest)], honest_lb)["scores"]["honest"],
            "honest_b": score_round(honest_b_ch, [("honest_b", honest_b_decide(honest_b_ch))], honest_b_lb)["scores"][
                "honest_b"
            ],
            "lazy": score_round(lazy_ch, [("lazy", lazy_decide(lazy_ch))], lazy_lb)["scores"]["lazy"],
            "drop_all": score_round(drop_ch, [("drop_all", drop_all_decide(drop_ch))], drop_lb)["scores"]["drop_all"],
            "random": score_round(rnd_ch, [("random", random_decide(rnd_ch, seed=i))], rnd_lb)["scores"]["random"],
            "copier": score_round(copy_ch, [("copier", replay_decide(copy_ch, prev_honest))], copy_lb)["scores"]["copier"],
            "poisoner": score_round(poi_ch, [("poisoner", poison_decide(poi_ch))], poi_lb)["scores"]["poisoner"],
        }
        # Same-round copy of a different miner's answers also fails: ids differ.
        other = honest_decide(honest_ch)
        scored_parts["sybil_same_ids"] = score_round(
            copy_ch, [("sybil", copy_decide(other))], copy_lb
        )["scores"]["sybil"]
        prev_honest = honest
        ema = ema_update(ema, scored_parts)
        history.append({"round": i, "scores": scored_parts})

    ranking = sorted(ema.items(), key=lambda kv: kv[1], reverse=True)
    honest_ema = float(ema.get("honest", 0.0))
    attacks = {k: float(ema.get(k, 0.0)) for k in ("lazy", "drop_all", "random", "copier", "poisoner")}
    gate = {
        "honest_in_band": HONEST_LO <= honest_ema <= HONEST_HI,
        "attacks_le_cap": all(v <= ATTACK_HI for v in attacks.values()),
        "honest_ema": honest_ema,
        "attacks": attacks,
    }
    result = {
        "rounds": rounds,
        "ema": ema,
        "ranking": ranking,
        "honest_last": last_honest,
        "history": history,
        "gate": gate,
        "note": "Local simulation only. Not a testnet score. Incentive v2.",
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main() -> None:
    result = run_simulation()
    print("ranking", result["ranking"])
    print("gate", json.dumps(result["gate"]))
    print("wrote", OUT_PATH)
    if not result["gate"]["honest_in_band"] or not result["gate"]["attacks_le_cap"]:
        raise SystemExit("sim gate failed")


if __name__ == "__main__":
    main()
