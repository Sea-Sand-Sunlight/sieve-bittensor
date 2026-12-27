# Sieve incentive mechanism

Commodity: unique, sourced, non-poisoned public records.

## Round

1. Validator publishes a challenge: `round_id`, candidate record ids, canary token.
2. Miner returns a decision for every candidate: keep or drop, plus `content_hash`.
3. Validator checks schema, hashes, completeness, and canaries.
4. Gold labels stay on the validator until scoring. Gold keep = unique, non-poison, length ≥ 40.
5. Score = F1 of the keep-set against gold.
6. Identical keep-sets after the first arrival are multiplied by 0.25 (copy / Sybil).
7. Scores enter an EMA (`alpha=0.3`). Weights are the normalized EMA.

## Attacks and expected score

| Miner | Behaviour | Expected |
|---|---|---|
| honest | drop poison, dups, short rows | high F1, first unique keep-set |
| lazy | keep everything | low precision, canary miss → 0 if canary kept |
| poisoner | keep canary and poison | 0 |
| copier / sybil | copy honest keep-set | 25% of originator |
| timeout / bad hash / missing id | invalid | 0 |

## Why Bittensor

Curation quality is cheap to copy and expensive to audit by hand. Competing miners plus a validator gold set make uniqueness and poison-filtering the paid work.

## Limits (stated)

- Fixture corpus, not a live crawl.
- HTTP demo is local. Submission NetUID is live testnet **792**, not localnet id 2.
- Gold labels in this prototype are derived from fixture flags. A later round can delay gold reveal.
