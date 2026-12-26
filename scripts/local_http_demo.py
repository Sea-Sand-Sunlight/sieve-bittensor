#!/usr/bin/env python3
"""Start three local miners and score one validator round. No chain."""

from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sieve.http_validator import run_round  # noqa: E402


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
        ("honest", 8091),
        ("lazy", 8092),
        ("poisoner", 8093),
    ]
    procs = []
    try:
        for strategy, port in miners:
            procs.append(
                subprocess.Popen(
                    [
                        sys.executable,
                        str(ROOT / "neurons" / "miner.py"),
                        "--port",
                        str(port),
                        "--strategy",
                        strategy,
                    ],
                    cwd=str(ROOT),
                )
            )
        urls = [f"http://127.0.0.1:{port}" for _, port in miners]
        for url in urls:
            wait_health(url)
        result = run_round(urls, "http-demo")
        print(json.dumps({"scores": result["scores"], "weights": result["weights"]}, indent=2))
        if result["scores"][urls[0]] <= result["scores"][urls[1]]:
            raise SystemExit("honest miner did not beat lazy miner")
        if result["scores"][urls[2]] != 0:
            raise SystemExit("poisoner was not zeroed")
    finally:
        for proc in procs:
            proc.terminate()
        for proc in procs:
            proc.wait(timeout=5)


if __name__ == "__main__":
    main()
