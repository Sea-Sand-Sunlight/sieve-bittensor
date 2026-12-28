#!/usr/bin/env python3
"""Start local miners and score one validator round. No chain."""

from __future__ import annotations

import json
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


def wait_health(url: str, tries: int = 40) -> None:
    for _ in range(tries):
        try:
            with urllib.request.urlopen(url + "/health", timeout=0.5) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.1)
    raise SystemExit(f"miner not healthy: {url}")


def main() -> None:
    miners = [
        ("honest", 8094, "2"),
        ("lazy", 8095, "3"),
        ("poisoner", 8096, "4"),
    ]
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
        for strategy, port, uid in miners:
            url = f"http://127.0.0.1:{port}"
            wait_health(url)
            urls.append(url)
            specs.append({"url": url, "uid": uid, "hotkey": MINER.ss58_address})
        result = run_round(specs, secret=b"sieve-local-secret", keypair=VAL, round_id="http-demo")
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
