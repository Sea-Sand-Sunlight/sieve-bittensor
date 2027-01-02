#!/usr/bin/env python3
"""U4 hard-mode gates. Prints scores and PASS/FAIL. Does not write pool records."""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sieve.hardpool import default_pool_id, load_pool  # noqa: E402
from sieve.incentive import score_one  # noqa: E402
from sieve.miner_logic import (  # noqa: E402
    Copier,
    drop_all_decide,
    honest_b_decide,
    honest_decide,
    honest_ml_decide,
    lazy_decide,
    poison_decide,
    random_decide,
)
from sieve.protocol import make_challenge  # noqa: E402
from sieve.sim import ATTACK_HI, GATE_ROUNDS, SIM_SECRET, Memorizer, _gate  # noqa: E402
from sieve.taskgen import generate_task  # noqa: E402

ROLES = ("honest_ml", "honest", "honest_b", "lazy", "drop_all", "random", "copier", "poisoner", "memorizer")
ATTACKS = ("lazy", "drop_all", "random", "copier", "poisoner")


def _task(round_id: str, uid: int, hard_share: float) -> tuple[dict, dict]:
    task = generate_task(
        secret=SIM_SECRET,
        block_hash="sim",
        uid=uid,
        round_id=round_id,
        hard_share=hard_share,
        pool_id=default_pool_id(),
    )
    challenge = make_challenge(round_id, task["records"])
    labels = {k: task[k] for k in ("gold_keep", "poison_ids", "cluster_of")}
    return challenge, labels


def run_rounds(rounds: int, hard_share: float, seed_round: str) -> dict:
    history = []
    totals = {k: 0.0 for k in ROLES}
    copier = Copier()
    memorizer = Memorizer()
    for i in range(rounds):
        ch, lb = _task(f"{seed_round}-{hard_share}-{i}", 2, hard_share)
        responses = {
            "honest_ml": honest_ml_decide(ch),
            "honest": honest_decide(ch),
            "honest_b": honest_b_decide(ch),
            "lazy": lazy_decide(ch),
            "drop_all": drop_all_decide(ch),
            "random": random_decide(ch, seed=i),
            "copier": copier.decide(ch),
            "poisoner": poison_decide(ch),
            "memorizer": memorizer.decide(ch),
        }
        scored = {name: float(score_one(resp, ch, lb)["score"]) for name, resp in responses.items()}
        for name, value in scored.items():
            totals[name] += value
        history.append(scored)
        if (i + 1) % 50 == 0:
            print(f"h={hard_share} round {i+1}/{rounds}", flush=True)
    mean = {k: totals[k] / rounds for k in ROLES}
    return {"hard_share": hard_share, "rounds": rounds, "mean": mean, "history": history}


def bootstrap_ci(history: list[dict], key: str, draws: int = 1000, seed: int = 1) -> tuple[float, float, float]:
    rng = random.Random(seed)
    n = len(history)
    point = sum(row[key] for row in history) / n
    samples = []
    for _ in range(draws):
        acc = 0.0
        for _i in range(n):
            acc += history[rng.randrange(n)][key]
        samples.append(acc / n)
    samples.sort()
    lo = samples[int(0.025 * draws)]
    hi = samples[int(0.975 * draws) - 1]
    return point, lo, hi


def overlap(a: tuple[float, float], b: tuple[float, float]) -> bool:
    return not (a[1] < b[0] or b[1] < a[0])


def h4_v3() -> dict:
    from sieve.sim import run_simulation

    result = run_simulation(rounds=GATE_ROUNDS, seed_round="sim")
    gate = _gate(result["mean"])
    return {"passed": bool(gate["passed"]), "gate": gate, "mean": result["mean"]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=GATE_ROUNDS)
    parser.add_argument("--probe", action="store_true")
    args = parser.parse_args()
    rounds = 20 if args.probe else args.rounds
    load_pool(pool_id=default_pool_id())

    out = {"rounds": rounds, "shares": {}}
    for share in (1.0, 0.5, 0.75):
        block = run_rounds(rounds, share, "u4")
        cis = {role: bootstrap_ci(block["history"], role, seed=7) for role in ROLES}
        block["ci"] = {k: {"mean": v[0], "lo": v[1], "hi": v[2]} for k, v in cis.items()}
        out["shares"][str(share)] = {"mean": block["mean"], "ci": block["ci"]}
        print(f"== h={share} ==")
        for role in ROLES:
            m, lo, hi = cis[role]
            print(f"{role:12s} {m:.4f}  CI95 [{lo:.4f}, {hi:.4f}]")

    h1_block = out["shares"]["1.0"]
    ml = (h1_block["ci"]["honest_ml"]["lo"], h1_block["ci"]["honest_ml"]["hi"])
    ha = (h1_block["ci"]["honest"]["lo"], h1_block["ci"]["honest"]["hi"])
    h1 = h1_block["mean"]["honest_ml"] > h1_block["mean"]["honest"] and not overlap(ml, ha)

    def h2_h3(share: str) -> tuple[bool, bool, dict]:
        block = out["shares"][share]
        mem = (block["ci"]["memorizer"]["lo"], block["ci"]["memorizer"]["hi"])
        ml_ci = (block["ci"]["honest_ml"]["lo"], block["ci"]["honest_ml"]["hi"])
        h2 = block["mean"]["memorizer"] < block["mean"]["honest_ml"] and not overlap(mem, ml_ci)
        attacks_ok = all(block["mean"][k] <= ATTACK_HI for k in ATTACKS)
        order = block["mean"]["honest_ml"] > block["mean"]["honest"] > block["mean"]["honest_b"]
        h3 = attacks_ok and order
        detail = {"h2": h2, "h3": h3, "attacks_ok": attacks_ok, "order": order}
        return h2, h3, detail

    h2_05, h3_05, d05 = h2_h3("0.5")
    h2_075, h3_075, d075 = h2_h3("0.75")
    h4 = h4_v3() if not args.probe else {"passed": True, "note": "probe skips H4 500-round v3"}

    chosen = None
    if h2_05 and h3_05:
        chosen = 0.5
    elif h2_075 and h3_075:
        chosen = 0.75

    gates = {
        "H1": h1,
        "H2_h0.5": h2_05,
        "H3_h0.5": h3_05,
        "H2_h0.75": h2_075,
        "H3_h0.75": h3_075,
        "H4": bool(h4["passed"]),
        "chosen_h": chosen,
        "detail_0.5": d05,
        "detail_0.75": d075,
    }
    print("GATES", json.dumps(gates))
    archive = ROOT / "out" / "u4_gates.json"
    archive.parent.mkdir(parents=True, exist_ok=True)
    # means and CIs only; no pool records
    archive.write_text(json.dumps({"gates": gates, "shares": out["shares"], "h4": {"passed": h4["passed"]}}, indent=2) + "\n")
    print("wrote", archive)
    ok = h1 and chosen is not None and gates["H4"]
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
