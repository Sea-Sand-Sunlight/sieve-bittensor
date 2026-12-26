# Sieve demo video script

Target length: 90–150 seconds. No wallet password, mnemonic, or seed on screen.

## Shots

1. Title card: `Sieve — Bittensor Track 1`. One sentence: miners curate public records; validators score uniqueness and poison filtering.
2. Repo README: install and three local commands.
3. Terminal:

```bash
cd b5
python3 -m unittest discover -s tests -v
python3 -m sieve.sim
python3 scripts/local_http_demo.py
```

4. Hold the HTTP demo JSON: honest `1.0`, lazy `0.0`, poisoner `0.0`.
5. Incentive table in `docs/INCENTIVE.md`: copy penalty 0.25, canary miss → 0.
6. Testnet: show `btcli query timestamp --network test` and, after registration, the live NetUID. Do not show keyfiles.
7. Close: Track 1 needs a live testnet NetUID; mainnet is out of scope.

## Voice-over (English)

Sieve turns public-record cleaning into a Bittensor commodity. A validator publishes candidate ids and a canary. Miners return keep or drop plus a content hash. Gold labels stay hidden until scoring. Honest miners drop duplicates, poison, and short rows. Lazy miners keep everything and fail the canary. Poisoners score zero. Copied keep-sets keep only a quarter of the originator score. The local Mac demo already shows that ranking. Track 1 submission uses the live testnet NetUID, not the localnet id.
