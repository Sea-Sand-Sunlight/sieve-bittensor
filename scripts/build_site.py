#!/usr/bin/env python3
"""Build site/ for GitHub Pages from the snapshot and public round logs.

The sample round is taskgen v3 with hard_share 0. This script never reads the
validator-local pool, pool labels, or pool seed.
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SITE = ROOT / "site"
DEMO_SECRET = b"sieve-site-v3-demo"
DEMO_ROUND = "site-v3-1"


def latest_snapshot() -> Path:
    snaps = sorted((ROOT / "docs").glob("snapshot_*.json"))
    if len(snaps) != 1:
        raise SystemExit(f"expected one snapshot, found {len(snaps)}")
    return snaps[0]


def load_rounds(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def sample_v3_round() -> dict:
    from sieve.incentive import score_one
    from sieve.miner_logic import honest_decide
    from sieve.taskgen import generate_task

    task = generate_task(
        secret=DEMO_SECRET,
        block_hash="site",
        uid=2,
        round_id=DEMO_ROUND,
        hard_share=0.0,
    )
    if float(task.get("hard_share") or 0) != 0.0:
        raise SystemExit("sample round is not v3")
    challenge = {"round_id": DEMO_ROUND, "records": task["records"]}
    answer = honest_decide(challenge)
    scored = score_one(answer, challenge, task)
    gold = set(task["gold_keep"])
    poison = set(task["poison_ids"])
    decisions = {row["id"]: row for row in answer["decisions"]}
    rows = []
    for rec in task["records"]:
        rid = rec["id"]
        rows.append({
            "id": rid,
            "text": rec["text"],
            "keep": bool(decisions[rid]["keep"]),
            "reason": decisions[rid]["reason"],
            "gold_keep": rid in gold,
            "poison": rid in poison,
        })
    return {
        "source": "local taskgen v3, hard_share 0, honest-a answers",
        "round_id": DEMO_ROUND,
        "n": len(rows),
        "score": float(scored["score"]),
        "f1_dup": float(scored["f1_dup"]),
        "f1_poison": float(scored["f1_poison"]),
        "records": rows,
    }


def table(headers: list[str], rows: list[list[str]]) -> str:
    head = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    body = []
    for row in rows:
        body.append("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in row) + "</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def render(snap: dict, sample: dict, uid0: list[dict], uid1: list[dict]) -> str:
    epoch_rows = []
    for ep in snap["measured"]["epochs"]:
        w, inc = ep["weights"], ep["incentive"]
        epoch_rows.append([
            str(ep["epoch"]),
            str(ep["block"]),
            f"{w['0']['2']:.3f} / {w['0']['3']:.3f}",
            f"{w['1']['2']:.3f} / {w['1']['3']:.3f}",
            f"{inc['2']} / {inc['3']}",
        ])
    score_rows = []
    for rec in uid0 + uid1:
        scores = rec["scores"]
        score_rows.append([
            str(rec["validator_uid"]),
            str(rec["block"]),
            f"{scores['2']:.4f}",
            f"{scores['3']:.4f}",
            f"{scores['4']:.4f}",
            f"{scores['5']:.4f}",
            f"{scores['6']:.4f}",
        ])
    sample_rows = []
    for rec in sample["records"]:
        sample_rows.append([
            rec["id"],
            rec["text"],
            "keep" if rec["keep"] else "drop",
            rec["reason"],
            "keep" if rec["gold_keep"] else "drop",
            "yes" if rec["poison"] else "no",
        ])
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Sieve verify · NetUID {snap["netuid"]}</title>
  <style>
    body {{ font-family: sans-serif; margin: 2rem; max-width: 1100px; }}
    table {{ border-collapse: collapse; width: 100%; margin: 1rem 0 2rem; }}
    th, td {{ border: 1px solid #ccc; padding: 0.35rem 0.5rem; text-align: left; vertical-align: top; }}
    td:nth-child(2) {{ max-width: 36rem; }}
  </style>
</head>
<body>
  <h1>Sieve verify</h1>
  <p>Testnet NetUID {snap["netuid"]}, snapshot block {snap["block"]}, {html.escape(snap["utc"])}.
     Live rounds mix a validator-local pool with hidden labels. This page never prints pool records or pool labels.</p>
  <h2>Weights by epoch</h2>
  {table(["Epoch", "Block", "UID 0 weight (2 / 3)", "UID 1 weight (2 / 3)", "Incentive (2 / 3)"], epoch_rows)}
  <h2>Score history by UID</h2>
  <p>Public sample rounds from the two validators. Columns are UID 2 through UID 6.</p>
  {table(["Validator", "Block", "UID 2", "UID 3", "UID 4", "UID 5", "UID 6"], score_rows)}
  <h2>One v3 round</h2>
  <p>{html.escape(sample["source"])}. Score {sample["score"]:.4f}.
     Gold keep is the first clean record of each duplicate cluster. Poison rows should be dropped.</p>
  {table(["Id", "Text", "Miner", "Reason", "Gold", "Poison"], sample_rows)}
</body>
</html>
"""


def main() -> None:
    snap = json.loads(latest_snapshot().read_text())
    sample = sample_v3_round()
    uid0 = load_rounds(ROOT / "evidence" / "uid0_rounds.jsonl")
    uid1 = load_rounds(ROOT / "evidence" / "uid1_rounds.jsonl")
    SITE.mkdir(exist_ok=True)
    (SITE / "index.html").write_text(render(snap, sample, uid0, uid1))
    (SITE / "sample_round.json").write_text(json.dumps(sample, indent=2) + "\n")
    print(SITE)


if __name__ == "__main__":
    main()
