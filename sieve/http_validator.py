"""Query local miners over HTTP and score one round."""

from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.request
from typing import Any

from sieve.corpus import load_corpus
from sieve.incentive import ema_update, score_round
from sieve.protocol import make_challenge


def query_miner(url: str, challenge: dict[str, Any], timeout: float = 3.0) -> dict[str, Any] | None:
    body = json.dumps(challenge).encode("utf-8")
    req = urllib.request.Request(
        url.rstrip("/") + "/curate",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def run_round(miner_urls: list[str], round_id: str = "local-0") -> dict[str, Any]:
    candidate_ids = [row["id"] for row in load_corpus()]
    challenge = make_challenge(round_id, candidate_ids)
    ordered: list[tuple[str, dict[str, Any] | None]] = []
    for url in miner_urls:
        ordered.append((url, query_miner(url, challenge)))
    scored = score_round(challenge, ordered)
    scored["challenge"] = challenge
    scored["ema"] = ema_update({}, scored["scores"])
    return scored


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--miner", action="append", dest="miners", required=True)
    parser.add_argument("--round-id", default="local-0")
    args = parser.parse_args()
    result = run_round(args.miners, args.round_id)
    print(json.dumps({"scores": result["scores"], "weights": result["weights"]}, indent=2))


if __name__ == "__main__":
    main()
