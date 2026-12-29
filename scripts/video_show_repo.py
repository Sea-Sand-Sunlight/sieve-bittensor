#!/usr/bin/env python3
"""Repo, STATUS pointer, and self-check commands for the R5 demo video."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    print("Sieve  ·  data-curation subnet  ·  NetUID 792")
    print("Repo: https://github.com/Sea-Sand-Sunlight/sieve-bittensor")
    print()
    print("STATUS.md  —  metagraph at block 8765583, extrinsics, limitations")
    print("evidence/uid0_rounds.jsonl")
    print("evidence/uid1_rounds.jsonl")
    print()
    print("Self-check, no wallet:")
    print("  python3 scripts/show_testnet.py")
    print("  btcli subnet metagraph 792 --network test")
    print()
    print("taostats.io does not index Bittensor testnet.")
    print("Axon IP addresses are omitted from this demo.")
    status = (ROOT / "STATUS.md").read_text().splitlines()
    print()
    print(status[0])
    print(status[2][:110])


if __name__ == "__main__":
    main()
