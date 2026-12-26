#!/usr/bin/env python3
"""Miner entry. Local HTTP by default. Chain serve-axon comes after test TAO."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sieve.http_miner import serve


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8091)
    parser.add_argument("--strategy", default="honest")
    parser.add_argument("--network", default="local")
    parser.add_argument("--netuid", type=int, default=0)
    args = parser.parse_args()
    if args.network not in {"local", "offline"}:
        print(
            "chain mode waits for OD8b wallet + test TAO; refusing non-local network",
            file=sys.stderr,
        )
        sys.exit(2)
    serve(args.host, args.port, args.strategy)


if __name__ == "__main__":
    main()
