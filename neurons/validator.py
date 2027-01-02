#!/usr/bin/env python3
"""Validator entry. Discovers miners, scores unique tasks, sets EMA weights."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sieve.chain import (
    DEFAULT_MIN_VALIDATOR_STAKE,
    MetagraphView,
    MissingMetagraphColumn,
    can_validate,
    code_commit,
    is_rate_limited,
    is_validator,
    rate_limit_backoff,
    read_metagraph,
    select_miners,
)
from sieve.hardpool import LIVE_HARD_SHARE
from sieve.http_validator import run_round
from sieve.incentive import ema_update, load_ema, normalize_weights, save_ema

STATE_ROOT = ROOT / "out" / "validators"
LOG = STATE_ROOT / "validator.log"
WEIGHTS_RATE_LIMIT = 100
RATE_LIMIT_BACKOFF = 10
BURN_UID = "0"
# Two miner metagraph refreshes (60 s each) before a freshly bootstrapped validator queries.
BOOTSTRAP_SETTLE_S = 120.0


@dataclass(frozen=True)
class StatePaths:
    secret: Path
    ema: Path
    log: Path


def state_paths(
    hotkey: str,
    *,
    root: Path = STATE_ROOT,
    secret_path: str = "",
    ema_path: str = "",
    log_path: str = "",
) -> StatePaths:
    """Per-hotkey defaults for the secret, EMA state, and log."""
    safe = re.sub(r"[^A-Za-z0-9_-]", "_", hotkey)
    if not safe:
        raise ValueError("hotkey required for validator state paths")
    base = Path(root) / safe
    return StatePaths(
        secret=Path(secret_path) if secret_path else base / "validator.secret",
        ema=Path(ema_path) if ema_path else base / "ema_state.json",
        log=Path(log_path) if log_path else base / "validator.log",
    )


def log(msg: str) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    line = f"{datetime.now(timezone.utc).isoformat()} {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def load_secret(path: Path) -> bytes:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        data = path.read_bytes()
        if not data:
            raise RuntimeError(f"empty validator secret at {path}")
        return data
    secret = os.urandom(32)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(secret)
    return secret


def chain_weights(ema: dict[str, float]) -> dict[str, float]:
    """Normalized EMA weights; an all-zero EMA burns to UID 0."""
    if sum(max(0.0, float(v)) for k, v in ema.items() if k != BURN_UID) <= 0:
        return {BURN_UID: 1.0}
    return normalize_weights(ema, burn_uid=BURN_UID)


@dataclass
class WeightClock:
    last_set: int = 0
    rate_limit: int = WEIGHTS_RATE_LIMIT
    retry_at: int = 0

    def sync(self, view: MetagraphView, self_hotkey: str) -> None:
        me = view.by_hotkey(self_hotkey)
        if me is not None:
            self.last_set = max(self.last_set, me.last_update)

    def ready(self, block: int) -> bool:
        if block < self.retry_at:
            return False
        return not self.last_set or block - self.last_set >= self.rate_limit

    def succeeded(self, block: int) -> None:
        self.last_set = max(self.last_set, block)
        self.retry_at = 0

    def failed(self, block: int, err: Any) -> bool:
        if not is_rate_limited(err):
            return False
        self.retry_at = block + rate_limit_backoff(err, RATE_LIMIT_BACKOFF)
        return True


def extract_block_hash(info: Any) -> str | None:
    value = info.get("hash") if isinstance(info, dict) else getattr(info, "hash", None)
    if not value:
        return None
    text = str(value).strip()
    return text or None


async def read_round_state(client: Any, netuid: int) -> tuple[MetagraphView, int, str | None, int]:
    block = int(await client.block())
    try:
        block_hash = extract_block_hash(await client.read("block_info", block=block))
    except Exception as exc:
        log(f"block_hash read error block={block} {type(exc).__name__}: {exc}")
        block_hash = None
    view = await read_metagraph(client, netuid)
    try:
        rate_limit = int(await client.read("weights_rate_limit", netuid=netuid)) or WEIGHTS_RATE_LIMIT
    except Exception:
        rate_limit = WEIGHTS_RATE_LIMIT
    return view, block, block_hash, rate_limit


async def discover(netuid: int) -> tuple[MetagraphView, int, str | None, int]:
    import bittensor as bt

    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")
    async with bt.Subtensor("test") as client:
        return await read_round_state(client, netuid)


async def maybe_set_weights(
    netuid: int,
    weights: dict[str, float],
    *,
    keypair: Any,
    clock: WeightClock,
    block: int,
) -> bool:
    if not clock.ready(block):
        log(f"set_weights skip rate_limit block={block} last={clock.last_set} retry_at={clock.retry_at}")
        return False
    import bittensor as bt
    from bittensor.intents import SetWeights

    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")
    uids = [int(u) for u in weights]
    vals = [float(weights[u]) for u in weights]
    try:
        async with bt.Subtensor("test") as client:
            result = await client.execute(SetWeights(netuid=netuid, uids=uids, weights=vals), keypair)
    except Exception as exc:
        if clock.failed(block, exc):
            log(f"set_weights rate_limited backoff retry_at={clock.retry_at}: {exc}")
        else:
            log(f"set_weights error {type(exc).__name__}: {exc}")
        return False
    log(
        f"set_weights signer={keypair.ss58_address} success={result.success} "
        f"id={result.extrinsic_id} err={result.error} msg={result.message} weights={weights}"
    )
    if result.success:
        clock.succeeded(block)
        return True
    if clock.failed(block, result.error or result.message):
        log(f"set_weights rate_limited backoff retry_at={clock.retry_at}")
    return False


@dataclass
class BootstrapGate:
    """Self-check at the start of each round. Returns True only when querying miners is allowed."""

    settle_s: float = BOOTSTRAP_SETTLE_S
    now: Any = time.monotonic
    pending: bool = False
    burned_for: int | None = None
    query_at: float | None = None

    def allow(
        self,
        view: MetagraphView,
        *,
        keypair: Any,
        min_stake: float,
        clock: WeightClock,
        block: int,
        netuid: int,
    ) -> bool:
        me = view.by_hotkey(keypair.ss58_address)
        if me is None:
            log(f"self_check skip: hotkey not registered block={block}")
            return False
        if is_validator(me, min_stake):
            if not self.pending:
                return True
            if self.query_at is None:
                self.query_at = self.now() + self.settle_s
            left = self.query_at - self.now()
            if left > 0:
                log(f"bootstrap_settle wait={left:.0f}s block={block}")
                return False
            self.pending, self.query_at = False, None
            return True
        if not can_validate(me, min_stake):
            log(f"self_check skip: permit={me.permit} stake={me.stake:.2f} min_stake={min_stake} block={block}")
            return False
        self.pending, self.query_at = True, None
        if self.burned_for == me.block_at_registration:
            log(f"bootstrap_burn pending block={block} last_update={me.last_update}")
            return False
        if not clock.ready(block):
            log(f"bootstrap_burn wait rate_limit block={block} last={clock.last_set} retry_at={clock.retry_at}")
            return False
        log(f"bootstrap_burn uid={me.uid} block={block} weights={{'{BURN_UID}': 1.0}}")
        ok = asyncio.run(maybe_set_weights(netuid, {BURN_UID: 1.0}, keypair=keypair, clock=clock, block=block))
        if ok:
            self.burned_for = me.block_at_registration
        return False


def local_miners(urls: list[str]) -> list[dict[str, str]]:
    from sieve.auth import make_test_keypair

    miner_hk = make_test_keypair("//SieveTestMiner").ss58_address
    out = []
    for i, url in enumerate(urls, start=2):
        out.append({"url": url, "uid": str(i), "hotkey": miner_hk})
    return out


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--miner", action="append", dest="miners", default=[])
    parser.add_argument("--network", default="local")
    parser.add_argument("--netuid", type=int, default=0)
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--interval", type=float, default=30.0)
    parser.add_argument("--wallet", default="sieve-validator")
    parser.add_argument("--hotkey", default="default")
    parser.add_argument("--secret-path", default="", help="override the per-hotkey secret file")
    parser.add_argument("--ema-path", default="", help="override the per-hotkey EMA file")
    parser.add_argument("--log-path", default="", help="override the per-hotkey log file")
    parser.add_argument(
        "--min-validator-stake",
        type=float,
        default=DEFAULT_MIN_VALIDATOR_STAKE,
        help="minimum total stake (whole units) for a permitted hotkey to count as a validator",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.network not in {"local", "offline", "test"}:
        print("unknown network", file=sys.stderr)
        sys.exit(2)
    if args.network == "test" and args.netuid <= 0:
        print("testnet mode needs --netuid", file=sys.stderr)
        sys.exit(2)

    on_chain = args.network == "test"
    if on_chain:
        from bittensor.wallet import Wallet

        keypair = Wallet(name=args.wallet, hotkey=args.hotkey).hotkey
    else:
        from sieve.auth import make_test_keypair

        keypair = make_test_keypair()
    self_hotkey = keypair.ss58_address

    global LOG
    paths = state_paths(self_hotkey, secret_path=args.secret_path, ema_path=args.ema_path, log_path=args.log_path)
    LOG = paths.log
    startup = (
        f"validator start commit={code_commit()} network={args.network} netuid={args.netuid} "
        f"hotkey={self_hotkey} min_validator_stake={args.min_validator_stake}"
    )
    if on_chain:
        log(f"{startup} secret={paths.secret} ema={paths.ema}")
        secret = load_secret(paths.secret)
        ema = load_ema(paths.ema)
    else:
        print(startup, flush=True)
        secret = b"sieve-local-secret"
        ema = {}

    clock = WeightClock()
    bootstrap = BootstrapGate()
    round_n = 0
    while True:
        round_n += 1
        block = 0
        block_hash = f"{args.network}-{round_n}"
        if on_chain:
            try:
                view, block, found_hash, clock.rate_limit = asyncio.run(discover(args.netuid))
            except MissingMetagraphColumn as exc:
                log(f"round skip: fail closed {exc}")
                if not args.loop:
                    return
                time.sleep(args.interval)
                continue
            except Exception as exc:
                log(f"round skip: metagraph read error {type(exc).__name__}: {exc}")
                if not args.loop:
                    return
                time.sleep(args.interval)
                continue
            clock.sync(view, self_hotkey)
            if not bootstrap.allow(
                view,
                keypair=keypair,
                min_stake=args.min_validator_stake,
                clock=clock,
                block=block,
                netuid=args.netuid,
            ):
                if not args.loop:
                    return
                time.sleep(args.interval)
                continue
            if found_hash is None:
                log(f"round skip: block hash unavailable block={block}")
                if not args.loop:
                    return
                time.sleep(args.interval)
                continue
            block_hash = found_hash
            miners = select_miners(view, self_hotkey, args.min_validator_stake)
            if args.miners and not miners:
                # Optional override URLs keep the same UIDs if discovery is empty.
                miners = local_miners(args.miners)
        else:
            if not args.miners:
                print("local mode needs --miner", file=sys.stderr)
                sys.exit(2)
            miners = local_miners(args.miners)

        if miners:
            result = run_round(
                miners,
                secret=secret,
                keypair=keypair,
                round_id=f"{args.network}-{round_n}",
                block_hash=block_hash,
                hard_share=0.0 if args.network == "local" else LIVE_HARD_SHARE,
            )
            scores = result["scores"]
            reasons = {row["miner_id"]: row["reason"] for row in result["rows"]}
        else:
            scores, reasons = {}, {}
        ema = ema_update(ema, scores)
        weights = chain_weights(ema)
        payload = {"block": block, "scores": scores, "reasons": reasons, "ema": ema, "weights": weights}
        if not miners:
            payload["note"] = "no_miners"
        if on_chain:
            save_ema(paths.ema, ema)
            log(json.dumps(payload, sort_keys=True))
            asyncio.run(maybe_set_weights(args.netuid, weights, keypair=keypair, clock=clock, block=block))
        else:
            print(json.dumps(payload, indent=2))
        if not args.loop:
            return
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
