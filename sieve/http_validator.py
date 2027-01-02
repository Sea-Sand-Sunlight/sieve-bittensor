"""Query miners over HTTP with a per-miner task and btauth/1."""

from __future__ import annotations

import argparse
import json
import urllib.request
from typing import Any

from sieve.auth import sign_headers
from sieve.incentive import ema_update, score_round
from sieve.protocol import ROUND_TIMEOUT_S, make_challenge
from sieve.hardpool import LIVE_HARD_SHARE
from sieve.taskgen import generate_task


def query_miner(
    url: str,
    challenge: dict[str, Any],
    *,
    keypair: Any,
    receiver_ss58: str,
    timeout: float = ROUND_TIMEOUT_S,
) -> dict[str, Any] | None:
    body = json.dumps(challenge).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    headers.update(
        sign_headers(
            keypair,
            method="POST",
            path="/curate",
            body=body,
            receiver_ss58=receiver_ss58,
        )
    )
    req = urllib.request.Request(
        url.rstrip("/") + "/curate",
        data=body,
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception:
        # Any transport or decoding failure (reset, truncated body, timeout, bad JSON) scores 0.
        return None
    return payload if isinstance(payload, dict) else None


def run_round(
    miners: list[dict[str, str]],
    *,
    secret: bytes,
    keypair: Any,
    round_id: str = "local-0",
    block_hash: str = "local",
    timeout: float = ROUND_TIMEOUT_S,
    hard_share: float = LIVE_HARD_SHARE,
) -> dict[str, Any]:
    """Each miner gets its own task. `miners` items: url, uid, hotkey."""
    ordered: list[tuple[str, dict[str, Any] | None]] = []
    labels_by_uid: dict[str, dict[str, Any]] = {}
    challenges: dict[str, dict[str, Any]] = {}
    scores: dict[str, float] = {}
    rows = []
    for miner in miners:
        uid = str(miner["uid"])
        task = generate_task(
            secret=secret,
            block_hash=block_hash,
            uid=int(miner["uid"]),
            round_id=round_id,
            hard_share=hard_share,
        )
        challenge = make_challenge(f"{round_id}-u{uid}", task["records"])
        labels = {
            "gold_keep": task["gold_keep"],
            "poison_ids": task["poison_ids"],
            "cluster_of": task["cluster_of"],
        }
        response = query_miner(
            miner["url"],
            challenge,
            keypair=keypair,
            receiver_ss58=miner["hotkey"],
            timeout=timeout,
        )
        scored = score_round(challenge, [(uid, response)], labels)
        scores[uid] = scored["scores"][uid]
        rows.extend(scored["rows"])
        labels_by_uid[uid] = labels
        challenges[uid] = challenge
        ordered.append((uid, response))
    from sieve.incentive import normalize_weights

    return {
        "scores": scores,
        "weights": normalize_weights(scores),
        "rows": rows,
        "ema": ema_update({}, scores),
        "challenges": {k: {"round_id": v["round_id"], "n": len(v["records"])} for k, v in challenges.items()},
        "labels_held": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--miner", action="append", dest="miners", required=True)
    parser.add_argument("--round-id", default="local-0")
    args = parser.parse_args()
    from sieve.auth import make_test_keypair

    miners = []
    for i, url in enumerate(args.miners, start=2):
        miners.append({"url": url, "uid": str(i), "hotkey": make_test_keypair("//SieveTestMiner").ss58_address})
    result = run_round(
        miners,
        secret=b"sieve-local-secret",
        keypair=make_test_keypair(),
        round_id=args.round_id,
    )
    print(json.dumps({"scores": result["scores"], "weights": result["weights"]}, indent=2))


if __name__ == "__main__":
    main()
