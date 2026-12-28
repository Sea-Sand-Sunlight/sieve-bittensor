#!/usr/bin/env python3
"""Validator entry. Discovers miners, scores unique tasks, sets EMA weights."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import socket
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sieve.http_validator import run_round
from sieve.incentive import ema_update, load_ema, normalize_weights, save_ema

LOG = ROOT / "out" / "testnet_validator.log"
EMA_PATH = ROOT / "out" / "ema_state.json"
SECRET_PATH = ROOT / "out" / "validator.secret"
WEIGHTS_RATE_LIMIT = 100


def log(msg: str) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    line = f"{datetime.now(timezone.utc).isoformat()} {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def load_secret() -> bytes:
    SECRET_PATH.parent.mkdir(parents=True, exist_ok=True)
    if SECRET_PATH.exists():
        return SECRET_PATH.read_bytes().strip()
    secret = os.urandom(32)
    SECRET_PATH.write_bytes(secret)
    SECRET_PATH.chmod(0o600)
    return secret


def axon_url(raw: dict) -> str | None:
    axon = raw.get("axon_info") or raw.get("axon") or {}
    ip = axon.get("ip")
    port = int(axon.get("port") or 0)
    if not ip or not port:
        return None
    if isinstance(ip, int):
        ip = socket.inet_ntoa(int(ip).to_bytes(4, "big"))
    if ip in {"0.0.0.0", "0"}:
        return None
    return f"http://{ip}:{port}"


async def discover_miners(netuid: int, self_hotkey: str) -> tuple[list[dict[str, str]], int, str]:
    import bittensor as bt

    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")
    miners: list[dict[str, str]] = []
    async with bt.Subtensor("test") as client:
        block = int(await client.block())
        block_hash = str(block)
        try:
            info = await client.read("block_info", block=block)
            block_hash = str(getattr(info, "hash", None) or (info.get("hash") if isinstance(info, dict) else None) or block)
        except Exception:
            block_hash = str(block)
        neurons = await client.read("neurons", netuid=netuid)
        owner_hotkey = next((n.hotkey for n in neurons if int(n.uid) == 0), "")
        for n in neurons:
            uid = int(n.uid)
            if uid == 0 or n.hotkey == self_hotkey or n.hotkey == owner_hotkey:
                continue
            url = axon_url(n.raw if isinstance(n.raw, dict) else {})
            if not url:
                continue
            # UID 1 advertises :8092, but that port is not an HTTP miner.
            if url.endswith(":8092"):
                continue
            miners.append({"uid": str(uid), "hotkey": str(n.hotkey), "url": url})
        return miners, block, str(block_hash)


async def maybe_set_weights(
    netuid: int,
    weights: dict[str, float],
    *,
    wallet_name: str,
    hotkey_name: str,
    last_set_block: int,
    block: int,
) -> int:
    import bittensor as bt
    from bittensor.intents import SetWeights
    from bittensor.wallet import Wallet

    if last_set_block and block - last_set_block < WEIGHTS_RATE_LIMIT:
        log(f"set_weights skip rate_limit block={block} last={last_set_block}")
        return last_set_block
    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")
    uids = [int(u) for u in weights]
    vals = [float(weights[u]) for u in weights]
    wallet = Wallet(name=wallet_name, hotkey=hotkey_name)
    async with bt.Subtensor("test") as client:
        intent = SetWeights(netuid=netuid, uids=uids, weights=vals)
        result = await client.execute(intent, wallet.hotkey)
        log(
            f"set_weights signer={wallet.hotkey.ss58_address} success={result.success} "
            f"id={result.extrinsic_id} err={result.error} msg={result.message} weights={weights}"
        )
        if result.success:
            return block
    return last_set_block


def local_miners(urls: list[str]) -> list[dict[str, str]]:
    from sieve.auth import make_test_keypair

    miner_hk = make_test_keypair("//SieveTestMiner").ss58_address
    out = []
    for i, url in enumerate(urls, start=2):
        out.append({"url": url, "uid": str(i), "hotkey": miner_hk})
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--miner", action="append", dest="miners", default=[])
    parser.add_argument("--network", default="local")
    parser.add_argument("--netuid", type=int, default=0)
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--interval", type=float, default=30.0)
    parser.add_argument("--wallet", default="sieve-validator")
    parser.add_argument("--hotkey", default="default")
    parser.add_argument("--ema-path", default="")
    parser.add_argument("--log-path", default="")
    args = parser.parse_args()
    global LOG, EMA_PATH
    if args.log_path:
        LOG = Path(args.log_path)
    if args.ema_path:
        EMA_PATH = Path(args.ema_path)
    if args.network not in {"local", "offline", "test"}:
        print("unknown network", file=sys.stderr)
        sys.exit(2)
    if args.network == "test" and args.netuid <= 0:
        print("testnet mode needs --netuid", file=sys.stderr)
        sys.exit(2)

    secret = load_secret() if args.network == "test" else b"sieve-local-secret"
    ema = load_ema(EMA_PATH) if args.network == "test" else {}
    last_set = 0
    round_n = 0
    keypair = None
    self_hotkey = ""
    if args.network == "test":
        from bittensor.wallet import Wallet

        wallet = Wallet(name=args.wallet, hotkey=args.hotkey)
        keypair = wallet.hotkey
        self_hotkey = wallet.hotkey.ss58_address
    else:
        from sieve.auth import make_test_keypair

        keypair = make_test_keypair()
        self_hotkey = keypair.ss58_address

    while True:
        round_n += 1
        block = 0
        block_hash = f"{args.network}-{round_n}"
        if args.network == "test":
            miners, block, block_hash = asyncio.run(discover_miners(args.netuid, self_hotkey))
            if args.miners:
                # Optional override URLs keep the same UIDs if discovery is empty.
                if not miners:
                    miners = local_miners(args.miners)
        else:
            if not args.miners:
                print("local mode needs --miner", file=sys.stderr)
                sys.exit(2)
            miners = local_miners(args.miners)
        if not miners:
            payload = {"scores": {}, "weights": {"0": 1.0}, "note": "no_miners"}
        else:
            result = run_round(
                miners,
                secret=secret,
                keypair=keypair,
                round_id=f"{args.network}-{round_n}",
                block_hash=block_hash,
            )
            reasons = {row["miner_id"]: row["reason"] for row in result["rows"]}
            ema = ema_update(ema, result["scores"])
            weights = normalize_weights(ema)
            payload = {"scores": result["scores"], "reasons": reasons, "ema": ema, "weights": weights}
            if args.network == "test":
                save_ema(EMA_PATH, ema)
        if args.network == "test":
            log(json.dumps(payload, sort_keys=True))
            scores_now = payload.get("scores") or {}
            ema_now = payload.get("ema") or {}
            if scores_now and all(float(v) <= 0 for v in scores_now.values()) and all(
                float(v) <= 0 for v in ema_now.values()
            ):
                log("set_weights skip: all scores 0 and empty EMA; not burning on a missed round")
            else:
                try:
                    last_set = asyncio.run(
                        maybe_set_weights(
                            args.netuid,
                            payload["weights"],
                            wallet_name=args.wallet,
                            hotkey_name=args.hotkey,
                            last_set_block=last_set,
                            block=block,
                        )
                    )
                except Exception as exc:
                    log(f"set_weights error {type(exc).__name__}: {exc}")
        else:
            print(json.dumps(payload, indent=2))
        if not args.loop:
            return
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
