# Sieve incentive mechanism

Commodity: unique, non-poisoned public records.

## Round

1. The validator builds a private batch of 64 records for each miner. Seed = HMAC(validator secret, block hash ‖ uid ‖ round id). Record ids are random. The challenge carries only `id` and `text`.
2. The miner returns a decision for every record: `keep` (JSON boolean), `content_hash`, and `reason`.
3. The validator checks schema, hashes, completeness, and the 12 second timeout.
4. Labels stay on the validator. Gold keep = one representative per duplicate cluster, excluding poison and junk.
5. `F1_dup` is the F1 of the keep-set against gold among non-poison rows. `F1_poison` is the F1 of dropped poison/junk rows against the poison set.
6. Score = `(F1_dup × F1_poison)²`. Keep-all zeros poison F1. Drop-all zeros dup F1. The square pushes a random miner under 0.15.
7. Scores enter an EMA (`alpha=0.3`) keyed by UID and stored on disk. Weights are the normalized EMA. A zero score gets weight 0. If every miner is zero, weight goes to UID 0 (burn). There is no fallback weight of 1.0.
8. Each miner receives a different batch, so copying another miner's keep-set does not transfer. Sybil groups with identical keep-sets are logged, not order-penalised.

Requests use `btauth/1`: the validator signs the body; the miner checks freshness (30 s), replay, and that the caller hotkey has a validator permit.

## Attacks and expected score

Local simulation, 8 rounds, measured 28/12/2026. Not a testnet score.

| Miner | Behaviour | EMA |
|---|---|---|
| honest | normalised hash + MinHash + regex | ≈ 0.825 |
| honest-b | exact hash + regex, misses near-dups | ≈ 0.674 |
| random | keep each row with probability 0.5 | ≈ 0.095 |
| lazy / keep-all | keep everything | 0 |
| drop-all | drop everything | 0 |
| copier | replay the previous round | 0 |
| poisoner | keep poison | 0 |
| timeout / bad hash / `keep` not a bool | invalid | 0 |

The honest baseline is intentionally below 1.0 so miners can still compete. Subtle poison rows are left for that headroom.

## Why Bittensor

Dedup with MinHash is cheap on one machine. The paid work is staying ahead of miners who skip near-dups, keep poison, or replay old answers, under a public weight vector. Competing miners plus a validator-held label set make that audit continuous.

## Limits (stated)

- Batches are synthetic English sentences written for this subnet, not a live crawl. License: `sieve/taskgen.py`.
- A miner can try to learn the generator. The stated path is to rotate transform families, add a human audit set, and later accept red-team poison samples.
- HTTP axons currently advertise a LAN address. A judge verifies the subnet with `scripts/show_testnet.py` or `btcli`, not with taostats mainnet.
- On testnet, two validators and five miners run on one Mac, and all five miners share one coldkey. The owner validator holds most of the active validator stake, so on-chain incentive mostly follows its weights. Measured epochs are in `docs/TESTNET.md`.
- Mainnet is out of scope for this hackathon.
