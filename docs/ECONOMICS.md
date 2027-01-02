# Economics

Figures below are testnet measurements or listed costs. They are not a revenue forecast.

## Emission

At snapshot block 8792195, 2027-01-02 UTC, raw chain emission was:

| UID | Role | Incentive | Emission |
|---|---|---:|---:|
| 0 | owner, validator | 0 | 145274429564 |
| 1 | validator | 0 | 2326394406 |
| 2 | honest-ml | 39985 | 90057531609 |
| 3 | honest | 25549 | 57543292361 |
| 4 | lazy | 0 | 0 |
| 5 | copier | 0 | 0 |
| 6 | poisoner | 0 | 0 |

Incentive is the raw u16 chain value. Emission is the raw chain integer. UID 2 and UID 3 split miner incentive. UID 4–6 earned 0. The owner validator held 98.3% of validator stake, so Yuma consensus follows its weights. Full table: [`STATUS.md`](../STATUS.md).

Testnet TAO has no sale price in this note.

## Costs

- Registration burn on NetUID 792 was 0.0005 test TAO on 2027-01-01 UTC.
- The two public miners share one VPS listed at $20 per month ([`SCALE.md`](SCALE.md)).
- The two validators and miners UID 4–6 run on one Mac. No separate cloud bill is recorded for that host.
- A new miner needs a public IPv4, one open TCP port, and the registration burn.

## Sybil brake

Weights follow `EMA^p` with p = 5. Copies of a weaker miner lose to one stronger miner. Copies of the strongest miner still split that miner's share. On seed `sieve-limit-v1`, 500 rounds, last-250-round mean, one honest-b beside one honest-a receives share 0.1227; five receive 0.4146. `max_allowed_uids` was 256. Those limits, plus the registration burn and pruning, are the remaining brake. Numbers: [`limit_measures.json`](limit_measures.json) and [`INCENTIVE.md`](INCENTIVE.md).
