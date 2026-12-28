#!/usr/bin/env python3
"""Miner entry. Serves HTTP /curate. Testnet mode refreshes validator permits."""

from __future__ import annotations

import argparse
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sieve.http_miner import serve


def _refresh_permits(gate_holder: dict, netuid: int, interval: float = 60.0) -> None:
    import asyncio
    import os

    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")

    async def once() -> dict[str, int]:
        import bittensor as bt

        permits: dict[str, int] = {}
        async with bt.Subtensor("test") as client:
            neurons = await client.read("neurons", netuid=netuid)
            for n in neurons:
                if n.validator_permit:
                    permits[str(n.hotkey)] = 1
        return permits

    while True:
        try:
            permits = asyncio.run(once())
            gate = gate_holder.get("gate")
            if gate is not None and permits:
                gate.set_permits(permits)
                print(f"permits refreshed n={len(permits)}", flush=True)
        except Exception as exc:
            print(f"permit refresh error {type(exc).__name__}: {exc}", flush=True)
        time.sleep(interval)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=8091)
    parser.add_argument("--strategy", default="honest")
    parser.add_argument("--network", default="local")
    parser.add_argument("--netuid", type=int, default=0)
    parser.add_argument("--hotkey-ss58", default="")
    parser.add_argument("--permit", action="append", default=[])
    parser.add_argument("--wallet", default="")
    parser.add_argument("--hotkey", default="default")
    args = parser.parse_args()
    host = args.host or ("0.0.0.0" if args.network == "test" else "127.0.0.1")

    self_ss58 = args.hotkey_ss58
    permits: dict[str, int] = {}
    for item in args.permit:
        ss58, _, crypto = item.partition(":")
        permits[ss58] = int(crypto or "1")

    if args.wallet:
        import bittensor as bt

        wallet = bt.Wallet(name=args.wallet, hotkey=args.hotkey)
        self_ss58 = wallet.hotkeypub.ss58_address

    if args.network in {"local", "offline"}:
        if not self_ss58:
            from sieve.auth import make_test_keypair

            self_ss58 = make_test_keypair("//SieveTestMiner").ss58_address
            permits[make_test_keypair().ss58_address] = 1
        serve(host, args.port, args.strategy, self_hotkey_ss58=self_ss58, permits=permits)
        return

    if args.network != "test" or args.netuid <= 0:
        print("chain mode needs --network test --netuid <id>", file=sys.stderr)
        sys.exit(2)
    if not self_ss58:
        print("testnet miner needs --wallet or --hotkey-ss58", file=sys.stderr)
        sys.exit(2)

    from sieve.http_miner import MinerHandler
    from sieve.auth import AuthGate
    from http.server import ThreadingHTTPServer

    gate = AuthGate(self_ss58)
    if permits:
        gate.set_permits(permits)
    holder = {"gate": gate}
    try:
        import asyncio
        import os

        os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")

        async def _once() -> dict[str, int]:
            import bittensor as bt

            out: dict[str, int] = {}
            async with bt.Subtensor("test") as client:
                neurons = await client.read("neurons", netuid=args.netuid)
                for n in neurons:
                    if n.validator_permit:
                        out[str(n.hotkey)] = 1
            return out

        first = asyncio.run(_once())
        if first:
            gate.set_permits(first)
            print(f"permits initial n={len(first)}", flush=True)
    except Exception as exc:
        print(f"permit initial error {type(exc).__name__}: {exc}", flush=True)
    threading.Thread(target=_refresh_permits, args=(holder, args.netuid), daemon=True).start()
    MinerHandler.strategy = args.strategy
    MinerHandler.require_auth = True
    MinerHandler.gate = gate
    print(f"miner testnet netuid={args.netuid} http://{host}:{args.port}", flush=True)
    ThreadingHTTPServer((host, args.port), MinerHandler).serve_forever()


if __name__ == "__main__":
    main()
