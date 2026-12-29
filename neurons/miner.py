#!/usr/bin/env python3
"""Miner entry. Serves HTTP /curate. Testnet mode refreshes the validator set."""

from __future__ import annotations

import argparse
import asyncio
import ipaddress
import os
import sys
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sieve.chain import (
    DEFAULT_MIN_VALIDATOR_STAKE,
    MissingMetagraphColumn,
    code_commit,
    read_metagraph,
    validator_hotkeys,
)
from sieve.http_miner import serve

PUBLIC_IP_URL = "https://api.ipify.org"


def _ssl_env() -> None:
    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")


async def fetch_validators(netuid: int, min_stake: float) -> dict[str, int]:
    import bittensor as bt

    _ssl_env()
    async with bt.Subtensor("test") as client:
        view = await read_metagraph(client, netuid)
    return validator_hotkeys(view, min_stake)


def refresh_permits_once(gate_holder: dict, netuid: int, min_stake: float) -> None:
    """Replace the validator set; on any read failure the previous set stays in place."""
    try:
        permits = asyncio.run(fetch_validators(netuid, min_stake))
        gate = gate_holder.get("gate")
        if gate is not None:
            gate.set_permits(permits)
            print(f"permits refreshed n={len(permits)}", flush=True)
    except MissingMetagraphColumn as exc:
        print(f"permit refresh fail closed, keeping previous set: {exc}", flush=True)
    except Exception as exc:
        print(f"permit refresh error {type(exc).__name__}: {exc}", flush=True)


def _refresh_permits(gate_holder: dict, netuid: int, min_stake: float, interval: float = 60.0) -> None:
    while True:
        time.sleep(interval)
        refresh_permits_once(gate_holder, netuid, min_stake)


def resolve_external_ip(explicit: str) -> str:
    ip = explicit.strip()
    if not ip:
        with urllib.request.urlopen(PUBLIC_IP_URL, timeout=10) as resp:
            ip = resp.read().decode("ascii").strip()
    addr = ipaddress.IPv4Address(ip)
    if addr.is_unspecified or addr.is_loopback:
        raise ValueError(f"external ip {ip} is not reachable by validators")
    return str(addr)


async def serve_axon(client: Any, keypair: Any, netuid: int, ip: str, port: int) -> str:
    """Advertise ip:port on chain for this miner's hotkey unless it is already advertised."""
    from bittensor.intents import ServeAxon

    view = await read_metagraph(client, netuid)
    me = view.by_hotkey(keypair.ss58_address)
    if me is None:
        raise RuntimeError(f"hotkey {keypair.ss58_address} is not registered on netuid {netuid}")
    target = f"http://{ip}:{port}"
    if me.axon == target:
        return f"axon already served uid={me.uid} {target}"
    result = await client.execute(ServeAxon(netuid=netuid, ip=ip, port=port), keypair)
    if not result.success:
        raise RuntimeError(f"serve_axon failed: {result.error or result.message}")
    return f"axon served uid={me.uid} {target} id={result.extrinsic_id}"


async def _serve_axon_on_chain(keypair: Any, netuid: int, ip: str, port: int) -> str:
    import bittensor as bt

    _ssl_env()
    async with bt.Subtensor("test") as client:
        return await serve_axon(client, keypair, netuid, ip, port)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=8091)
    parser.add_argument("--strategy", default="honest")
    parser.add_argument("--network", default="local")
    parser.add_argument("--netuid", type=int, default=0)
    parser.add_argument("--hotkey-ss58", default="")
    parser.add_argument("--permit", action="append", default=[], help="local mode only: validator ss58[:crypto]")
    parser.add_argument("--wallet", default="")
    parser.add_argument("--hotkey", default="default")
    parser.add_argument(
        "--min-validator-stake",
        type=float,
        default=DEFAULT_MIN_VALIDATOR_STAKE,
        help="minimum total stake (whole units) for a permitted hotkey to count as a validator",
    )
    parser.add_argument("--serve-axon", action="store_true", help="advertise this miner's endpoint on chain")
    parser.add_argument("--external-ip", default="", help="IPv4 to advertise; detected when omitted")
    parser.add_argument("--external-port", type=int, default=0, help="port to advertise; defaults to --port")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    host = args.host or ("0.0.0.0" if args.network == "test" else "127.0.0.1")
    print(
        f"miner start commit={code_commit()} network={args.network} netuid={args.netuid} strategy={args.strategy}",
        flush=True,
    )

    self_ss58 = args.hotkey_ss58
    permits: dict[str, int] = {}
    for item in args.permit:
        ss58, _, crypto = item.partition(":")
        permits[ss58] = int(crypto or "1")

    wallet = None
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
    if permits:
        print("ignoring --permit on testnet; validators come from the metagraph", file=sys.stderr)

    from http.server import ThreadingHTTPServer

    from sieve.auth import AuthGate
    from sieve.http_miner import MinerHandler

    gate = AuthGate(self_ss58)
    holder = {"gate": gate}
    try:
        first = asyncio.run(fetch_validators(args.netuid, args.min_validator_stake))
        gate.set_permits(first)
        print(f"permits initial n={len(first)} min_validator_stake={args.min_validator_stake}", flush=True)
    except Exception as exc:
        print(f"permit initial error {type(exc).__name__}: {exc}", flush=True)
    threading.Thread(
        target=_refresh_permits, args=(holder, args.netuid, args.min_validator_stake), daemon=True
    ).start()
    MinerHandler.strategy = args.strategy
    MinerHandler.require_auth = True
    MinerHandler.gate = gate
    server = ThreadingHTTPServer((host, args.port), MinerHandler)

    if args.serve_axon:
        if wallet is None:
            print("--serve-axon needs --wallet", file=sys.stderr)
            sys.exit(2)
        try:
            ip = resolve_external_ip(args.external_ip)
            port = args.external_port or args.port
            print(asyncio.run(_serve_axon_on_chain(wallet.hotkey, args.netuid, ip, port)), flush=True)
        except Exception as exc:
            print(f"serve_axon error {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
            sys.exit(1)

    print(f"miner testnet netuid={args.netuid} http://{host}:{args.port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
