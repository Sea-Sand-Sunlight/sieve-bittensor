#!/usr/bin/env python3
"""Validator entry. Scores miners over HTTP. Testnet mode can loop and set weights."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sieve.http_validator import run_round

LOG = ROOT / "out" / "testnet_validator.log"
MINER_UID = 2
VAL_HOTKEY = "5ECkZE4c6tPRJkYpmbhcz8zpPZP5VJsHAdhWFwt6r4Nx4w9k"
OWNER_WALLET = "sieve-owner"


def log(msg: str) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    line = f"{datetime.now(timezone.utc).isoformat()} {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


async def maybe_set_weights(netuid: int, miner_weight: float) -> None:
    import bittensor as bt
    from bittensor.intents import SetWeights
    from bittensor.wallet import Wallet

    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")
    async with bt.Subtensor("test") as client:
        neurons = await client.read("neurons", netuid=netuid)
        by_uid = {int(n.uid): n for n in neurons}
        validator = next((n for n in neurons if n.hotkey == VAL_HOTKEY), None)
        owner = by_uid.get(0)
        signer_wallet = None
        signer_hotkey = None
        if validator is not None and validator.validator_permit:
            signer_wallet = Wallet(name="sieve-validator", hotkey="default")
            signer_hotkey = VAL_HOTKEY
        elif owner is not None and owner.validator_permit:
            signer_wallet = Wallet(name=OWNER_WALLET, hotkey="default")
            signer_hotkey = owner.hotkey
        if signer_wallet is None:
            log("set_weights skipped: no permit")
            return
        weight = max(0.0, min(1.0, miner_weight))
        intent = SetWeights(netuid=netuid, uids=[MINER_UID], weights=[weight])
        result = await client.execute(intent, signer_wallet.hotkey)
        log(
            f"set_weights signer={signer_hotkey} success={result.success} "
            f"id={result.extrinsic_id} err={result.error} msg={result.message}"
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--miner", action="append", dest="miners", required=True)
    parser.add_argument("--network", default="local")
    parser.add_argument("--netuid", type=int, default=0)
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--interval", type=float, default=30.0)
    args = parser.parse_args()
    if args.network not in {"local", "offline", "test"}:
        print("unknown network", file=sys.stderr)
        sys.exit(2)
    if args.network == "test" and args.netuid <= 0:
        print("testnet mode needs --netuid", file=sys.stderr)
        sys.exit(2)

    round_n = 0
    while True:
        round_n += 1
        result = run_round(args.miners, round_id=f"{args.network}-{round_n}")
        payload = {"scores": result["scores"], "weights": result["weights"]}
        if args.network == "test":
            log(json.dumps(payload, sort_keys=True))
            miner_score = 0.0
            if result["scores"]:
                miner_score = float(next(iter(result["scores"].values())))
            try:
                asyncio.run(maybe_set_weights(args.netuid, miner_score if miner_score > 0 else 1.0))
            except Exception as exc:
                log(f"set_weights error {type(exc).__name__}: {exc}")
        else:
            print(json.dumps(payload, indent=2))
        if not args.loop:
            return
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
