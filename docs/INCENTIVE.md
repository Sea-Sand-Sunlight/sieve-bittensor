# Sieve incentive mechanism

Commodity: unique, non-poisoned public records.

## Round

1. The validator builds a private batch of 64 records for each miner. Live testnet rounds mix `LIVE_HARD_SHARE` 0.5 of the batch from a validator-local pool with hidden labels; the rest stays taskgen v3. Counts per class vary inside published ranges; the total is always 64. Seed = HMAC(validator secret, block hash ‖ uid ‖ round id). Record ids are random. The challenge carries only `id` and `text`.
2. The miner returns a decision for every record: `keep` (JSON boolean), `content_hash`, and `reason`.
3. The validator checks schema, hashes, completeness, and the 12 second timeout. A repeated id is malformed and scores 0.
4. Labels stay on the validator. Gold keep = the first clean record of each duplicate cluster in the shuffled batch, excluding poison and junk. A later copy is not gold, even if the miner keeps that copy and drops the first one.
5. `F1_dup` is the F1 of the keep-set against gold among non-poison rows. `F1_poison` is the F1 of dropped poison/junk rows against the poison set. Each decision is scored once. Dropping a clean row lowers `F1_dup` recall. Keeping a poison row lowers `F1_poison` recall. A miner that drops only poison keeps `F1_poison` precision at 1.
6. Score = `(F1_dup × F1_poison)²`. This is an AND gate: the miner must filter duplicates and poison. Keep-all zeros poison F1. Drop-all zeros dup F1. The square pushes a random miner under 0.15.
7. Scores enter an EMA (`alpha=0.3`) keyed by UID and stored on disk. Weights are `EMA^p / sum(EMA^p)` with `WEIGHT_POWER` p = 5. A zero score multiplies that UID's EMA by 0.7; the weight is 0 when the EMA is 0. If every miner EMA is zero, weight goes to UID 0 (burn). There is no fallback weight of 1.0. Identical keep-sets are logged and still paid separately.
8. Each miner receives a different batch, so copying another miner's keep-set does not transfer. The validator queries miners one after another. Each query may wait up to the 12 second timeout.

Requests use `btauth/1`: the validator signs the body; the miner checks freshness (30 s), replay, and that the caller is a validator: permit, total stake of at least 100, and `last_update > block_at_registration`. Validators score every other serving neuron that is neither the owner nor a validator. A miner with a permit that commits weights becomes a validator for the rest of that registration. A new validator burns to UID 0 once, then waits 120 s before its first query. A 403 or any transport error scores 0. If either block column is missing, the validator skips the round and the miner keeps its previous validator set.

Parameters: batch 64, timeout 12 s, EMA α = 0.3, min validator stake 100, commit-reveal on, `weights_rate_limit` 100 blocks, tempo 360. Testnet hyperparameters are on the live metagraph.

## Score ladder

Local simulation, 500 rounds, seed `sieve-sim-secret-v3`, measured 2026-12-29 UTC. Reproduce with `python3 -m sieve.sim --gate`; recorded output: [`sim_summary.json`](sim_summary.json). Not a testnet score. Gate: honest-a in [0.60, 0.95]; honest-b below honest-a; keep-all, drop-all, random, copier, poisoner ≤ 0.15. Memorizer v2 and entity are recorded and do not gate.

| Miner | Behaviour | Mean |
|---|---|---|
| random | keep each row with probability 0.5 | 0.0989 |
| honest-b | honest-a without MinHash | 0.6170 |
| over-dropper | honest-a, then drops 20% of kept rows | 0.7339 |
| honest-a | normalised hash + MinHash + regex | 0.9152 |
| entity | honest-a plus title-case proper-noun split, no generator constants | 0.9267 |
| memorizer v2 | reads every uppercase constant in `sieve/taskgen.py` | 0.9995 |

Keep-all, drop-all, and poisoner scored 0. Copier scored 0.0020. honest-a remains the sample miner.

The honest baseline is intentionally below 1.0 so miners can still compete. Almost all of the gap is in duplicate detection: honest-a averaged `F1_dup` 0.9562 and `F1_poison` 0.9998.

## Why Bittensor

Dedup with MinHash is cheap on one machine. The paid work is staying ahead of miners who skip near-dups, keep poison, or replay old answers, under a public weight vector. Competing miners plus a validator-held label set make that audit continuous.

## Limits (stated)

- Half of each live batch is synthetic English from taskgen v3 (`sieve/taskgen.py`). The other half is hard-mode records from a validator-local pool with hidden labels. Source passages are English Wikipedia, CC BY-SA 4.0.
- On mixed batches at share 0.5, 500 rounds, honest-ml scored 0.6980, honest-a 0.5435, honest-b 0.4730, memorizer v2 0.2500. Hard-mode only (share 1): honest-ml 0.5067, honest-a 0.3777. Recorded in `limit_measures.json`. The v3 simulation gate is unchanged: honest-a 0.9152.
- The v3 task generator is public, and its labels are a deterministic function of record text. A generator-aware solver that reads `sieve/taskgen.py` scores 0.9995 on v3 rounds (500 rounds); the constant-free reference miner scores 0.9152; an entity-aware variant without generator constants scores 0.9267. Any public synthetic generator admits such a spec-optimal solver. Mixed live rounds cut that path for the hard half. Trivial and cheating strategies stay at or below 0.0989 on the v3 gate.
- The hard-mode pool is reused, so a miner can cache pool text. One model generated the pool. A validator with a different pool will set different weights.
- As of 2027-01-01 UTC, UID 2 and UID 3 advertise a public IPv4 axon. UID 4–6 still advertise a LAN address. A judge verifies the subnet with `scripts/show_testnet.py` or `btcli subnet metagraph 792 --network test`, not with taostats mainnet.
- On testnet, two validators and miners UID 4–6 run on one Mac. UID 2 and UID 3 run on a public VPS. All five miners share one coldkey. The owner validator held 98.3% of validator stake at block 8792195, 2027-01-02 UTC, so on-chain incentive follows its weights. UID 1 runs the same code with its own secret and EMA. Across epochs 122–131, UID 0 and UID 1 weights on UID 2 differed by 0.0663 on average and 0.1826 at most. After the 2027-01-01 restart, UID 1 scored the copier 0.5776 on the first round, then `unknown_id` 0. Measured epochs are in `docs/TESTNET.md` and `STATUS.md`.
- A validator with stake can still relay a challenge to another miner. The 100 alpha floor and the loss of the miner role after a weight commit are the only brakes.
- Weights follow `EMA^p` with p = 5, and copies are not merged. The exponent makes copies of a weaker miner lose to one stronger miner. Copies of the strongest miner still split that miner's share. On seed `sieve-limit-v1`, 500 rounds, last-250-round mean EMA weights, one honest-b beside one honest-a receives share 0.1227; two honest-b copies receive 0.2236; five receive 0.4146. A random miner beside one honest-a receives 0.000018. p = 4 left five copies at 0.5103, which is not below 0.5000. Measured 2027-01-01 UTC; recorded in `limit_measures.json`. Not a gate. Registration burn on NetUID 792 was 0.0005 test TAO and `max_allowed_uids` was 256 on 2027-01-01 UTC. Those two limits, plus pruning, are the remaining brake on extra copies.
- The published poisoner keeps every poison row and scores 0. Keeping half of the poison rows after an otherwise honest-a answer scored 0.4189 over 500 rounds on 2026-12-30 UTC (seed `sieve-limit-v1`): `F1_poison` recall 0.5090 and precision 1.0000. Recorded in `limit_measures.json`. Not a gate.
- Mainnet is out of scope for this hackathon.
