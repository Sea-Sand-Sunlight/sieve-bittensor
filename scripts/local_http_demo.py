#!/usr/bin/env python3
"""Start local miners and score one validator round. No chain."""

from __future__ import annotations

import argparse
import json
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sieve.auth import make_test_keypair  # noqa: E402
from sieve.http_validator import run_round  # noqa: E402

VAL = make_test_keypair("//SieveTestValidator")
MINER = make_test_keypair("//SieveTestMiner")


def free_ports(count: int) -> list[int]:
    """Pick unused loopback ports so the demo never collides with running neurons."""
    socks = [socket.socket() for _ in range(count)]
    try:
        for s in socks:
            s.bind(("127.0.0.1", 0))
        return [s.getsockname()[1] for s in socks]
    finally:
        for s in socks:
            s.close()


def require_free(port: int) -> None:
    with socket.socket() as probe:
        probe.settimeout(0.5)
        if probe.connect_ex(("127.0.0.1", port)) == 0:
            raise SystemExit(f"port {port} is already in use")
    with socket.socket() as s:
        try:
            s.bind(("127.0.0.1", port))
        except OSError as exc:
            raise SystemExit(f"cannot bind port {port}: {exc}") from exc


def wait_health(url: str, strategy: str, proc: subprocess.Popen, tries: int = 100) -> None:
    for _ in range(tries):
        if proc.poll() is not None:
            raise SystemExit(f"miner {strategy} exited with code {proc.returncode} before serving {url}")
        try:
            with urllib.request.urlopen(url + "/health", timeout=0.5) as resp:
                health = json.loads(resp.read())
        except Exception:
            time.sleep(0.1)
            continue
        if health.get("strategy") != strategy:
            raise SystemExit(f"{url} serves strategy {health.get('strategy')!r}, expected {strategy!r}")
        if proc.poll() is not None:
            raise SystemExit(f"miner {strategy} exited with code {proc.returncode}")
        return
    raise SystemExit(f"miner not healthy: {url}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-port", type=int, help="first of three fixed ports (default: any free ports)")
    args = parser.parse_args()
    ports = [args.base_port + i for i in range(3)] if args.base_port else free_ports(3)
    for port in ports:
        require_free(port)
    miners = [(s, p, u) for (s, u), p in zip((("honest", "2"), ("lazy", "3"), ("poisoner", "4")), ports)]
    procs = []
    try:
        for strategy, port, _uid in miners:
            procs.append(
                subprocess.Popen(
                    [
                        sys.executable,
                        str(ROOT / "neurons" / "miner.py"),
                        "--port",
                        str(port),
                        "--strategy",
                        strategy,
                        "--hotkey-ss58",
                        MINER.ss58_address,
                        "--permit",
                        f"{VAL.ss58_address}:1",
                    ],
                    cwd=str(ROOT),
                )
            )
        urls = []
        specs = []
        for (strategy, port, uid), proc in zip(miners, procs):
            url = f"http://127.0.0.1:{port}"
            wait_health(url, strategy, proc)
            urls.append(url)
            specs.append({"url": url, "uid": uid, "hotkey": MINER.ss58_address})
        result = run_round(
            specs,
            secret=b"sieve-local-secret",
            keypair=VAL,
            round_id="http-demo",
            hard_share=0.0,
        )
        print(json.dumps({"scores": result["scores"], "weights": result["weights"]}, indent=2))
        if result["scores"]["2"] <= result["scores"]["3"]:
            raise SystemExit("honest miner did not beat lazy miner")
        if result["scores"]["4"] > 0.15:
            raise SystemExit("poisoner scored above 0.15")
    finally:
        for proc in procs:
            proc.terminate()
        for proc in procs:
            proc.wait(timeout=5)


if __name__ == "__main__":
    main()
