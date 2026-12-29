#!/usr/bin/env python3
"""Compact public metagraph for the R5 demo video. Omits axon records."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROLES = {
    0: "owner+val",
    1: "validator",
    2: "honest-a",
    3: "honest-b",
    4: "lazy",
    5: "copier",
    6: "poisoner",
}


def load_payload() -> dict:
    snap = os.environ.get("SIEVE_METAGRAPH_JSON")
    if snap:
        return json.loads(Path(snap).read_text())
    env = os.environ.copy()
    env.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")
    py = ROOT / ".venv" / "bin" / "python"
    exe = str(py) if py.exists() else sys.executable
    raw = subprocess.check_output(
        [exe, str(ROOT / "scripts" / "show_testnet.py")],
        cwd=ROOT,
        env=env,
        text=True,
    )
    start = raw.find("{")
    return json.loads(raw[start:])


def stake_alpha(text: str) -> str:
    token = str(text).split("\u03b1", 1)[0].replace(",", "")
    try:
        return f"{float(token):,.3f}"
    except ValueError:
        return str(text)


def main() -> None:
    data = load_payload()
    print(f"Sieve  testnet  NetUID {data['netuid']}  block {data['block']}  {data['state']}")
    print("Axon column omitted.")
    print()
    print(f"{'UID':<4} {'ROLE':<10} {'PERMIT':<7} {'ACTIVE':<7} {'STAKE_A':>12} {'INCENTIVE':>10}")
    for n in data["neurons"]:
        uid = int(n["uid"])
        print(
            f"{uid:<4} {ROLES.get(uid, '?'):<10} "
            f"{str(bool(n['validator_permit'])):<7} {str(bool(n['active'])):<7} "
            f"{stake_alpha(n['stake']):>12} {int(n['incentive']):>10}"
        )
    print()
    weights = data.get("weights") or {}
    for vid in ("0", "1"):
        row = weights.get(vid) or weights.get(int(vid)) or {}
        parts = []
        for uid in ("2", "3", "4", "5", "6"):
            val = row.get(uid, row.get(int(uid), 0.0))
            parts.append(f"UID{uid}={float(val):.3f}")
        print(f"weights UID{vid}:  " + "  ".join(parts))
    print()
    print("Incentive follows owner validator UID 0 (90.2% of validator stake).")
    print("Self-check: python3 scripts/show_testnet.py")
    print("Self-check: btcli subnet metagraph 792 --network test")


if __name__ == "__main__":
    main()
