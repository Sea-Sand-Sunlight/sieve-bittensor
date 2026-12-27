#!/usr/bin/env python3
"""Miner entry. Local HTTP by default. Testnet mode serves the same HTTP API."""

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
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=8091)
    parser.add_argument("--strategy", default="honest")
    parser.add_argument("--network", default="local")
    parser.add_argument("--netuid", type=int, default=0)
    args = parser.parse_args()
    host = args.host or ("0.0.0.0" if args.network == "test" else "127.0.0.1")
    if args.network in {"local", "offline"}:
        serve(host, args.port, args.strategy)
        return
    if args.network != "test" or args.netuid <= 0:
        print("chain mode needs --network test --netuid <id>", file=sys.stderr)
        sys.exit(2)
    print(
        f"miner testnet netuid={args.netuid} http://{host}:{args.port}",
        flush=True,
    )
    serve(host, args.port, args.strategy)


if __name__ == "__main__":
    main()
