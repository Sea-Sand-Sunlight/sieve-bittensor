#!/usr/bin/env python3
"""Print 30 random pool rows with labels for the H5 human read. Stdout only."""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sieve.hardpool import default_pool_id, load_pool, load_validator_seed  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=30)
    args = parser.parse_args()
    rows = load_pool(pool_id=default_pool_id())
    seed = load_validator_seed()
    rng = random.Random(int.from_bytes(seed[:8], "big") ^ 0x4850)
    sample = rng.sample(rows, min(args.n, len(rows)))
    for i, row in enumerate(sample, 1):
        label = "drop" if row.get("poison") or row["kind"] == "hard_paraphrase" else "keep"
        print(f"--- {i} kind={row['kind']} cluster={row['cluster']} gold={label}")
        print(row["text"])


if __name__ == "__main__":
    main()
