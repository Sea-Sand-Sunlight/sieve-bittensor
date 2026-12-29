# Sieve demo video script

Do **not** upload `out/sieve_demo_792.mp4`. That take leaks a local username and filesystem path, has no audio, and is not the submission video.

Target length for the replacement: 3–4 minutes. No wallet password, mnemonic, seed, username, or home path on screen. Build the replacement from slides and a clean terminal capture, with English voice-over and burned-in captions.

## Shots (replacement)

1. Title: `Sieve · data-curation subnet · NetUID 792`.
2. Problem and buyer: public dumps need dedup and poison filtering.
3. Commodity: keep one unique row; drop near-duplicates, junk, and poison.
4. Incentive: per-miner batch, labels stay on the validator, score = `(F1_dup × F1_poison)²`, EMA.
5. Local sim table from `python3 -m sieve.sim --gate` (500 rounds, 29/12/2026: honest-a 0.9152, honest-b 0.6170).
6. Live testnet: `python3 scripts/show_testnet.py` must show `"netuid": 792`. Metagraph table: `STATUS.md`.
7. Repo `https://github.com/Sea-Sand-Sunlight/sieve-bittensor`.
8. Close: Track 1 uses live testnet NetUID 792, not localnet id 2. Mainnet is out of scope.

## Voice-over (English)

Sieve turns public-record cleaning into a Bittensor commodity. The validator builds a fresh batch for each miner and keeps the labels. Miners return keep or drop plus a content hash. Honest miners drop duplicates, poison, and junk. Lazy miners keep everything and score zero. Copied answers from the previous round score zero because the ids change. The live testnet subnet is NetUID 792.
