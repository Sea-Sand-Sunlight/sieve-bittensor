#!/usr/bin/env python3
"""Validator entry. Scores local miners. Does not set chain weights yet."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sieve.http_validator import run_round


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--miner", action="append", dest="miners", required=True)
    parser.add_argument("--network", default="local")
    parser.add_argument("--netuid", type=int, default=0)
    args = parser.parse_args()
    if args.network not in {"local", "offline"}:
        print(
            "chain mode waits for OD8b wallet + test TAO; refusing non-local network",
            file=sys.stderr,
        )
        sys.exit(2)
    result = run_round(args.miners)
    print(json.dumps({"scores": result["scores"], "weights": result["weights"]}, indent=2))


if __name__ == "__main__":
    main()
