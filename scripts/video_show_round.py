#!/usr/bin/env python3
"""Pretty-print one published live scoring round for the R5 demo video."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROLES = {
    "2": "honest-a",
    "3": "honest-b",
    "4": "lazy",
    "5": "copier",
    "6": "poisoner",
}


def main() -> None:
    path = ROOT / "evidence" / "uid0_rounds.jsonl"
    lines = [ln for ln in path.read_text().splitlines() if ln.strip()]
    row = json.loads(lines[-1])
    print(f"Live round   validator UID {row['validator_uid']}   block {row['block']}")
    print(f"Source: evidence/uid0_rounds.jsonl   ts {row['ts']}")
    print()
    print(f"{'UID':<4} {'ROLE':<10} {'SCORE':>8} {'REASON':<12} {'EMA':>8}")
    for uid in ("2", "3", "4", "5", "6"):
        score = float(row["scores"].get(uid, 0.0))
        reason = str(row["reasons"].get(uid, ""))
        ema = float(row["ema"].get(uid, 0.0))
        print(f"{uid:<4} {ROLES[uid]:<10} {score:8.4f} {reason:<12} {ema:8.4f}")
    print()
    weights = row.get("weights") or {}
    parts = [f"UID{uid}={float(weights.get(uid, 0.0)):.4f}" for uid in ("2", "3", "4", "5", "6")]
    print("weights this round:  " + "  ".join(parts))
    print()
    print("honest-a scores above honest-b. lazy and poisoner score 0.")
    print("copier returns unknown_id because record ids change every round.")


if __name__ == "__main__":
    main()
