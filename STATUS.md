# STATUS

Testnet snapshot of Sieve, NetUID 792, at block 8792195, 2027-01-02 UTC. Raw values: [`docs/snapshot_8792195.json`](docs/snapshot_8792195.json). Axon IP addresses are omitted.

The measurement passed over epochs 122, 123, and 124. Incentive follows the owner validator UID 0, which held 98.3% of validator stake at block 8792195, 2027-01-02 UTC. This page is the public metagraph and extrinsic record.

## Metagraph at block 8792195, 2027-01-02 UTC

Stake is the metagraph `total_stake`, the same column `btcli subnet metagraph` prints and `metagraph_total_stake` in `show_testnet.py`. Incentive is the raw u16 chain value. Emission is the raw chain integer. Miners can show `active=false` because they do not set weights. UID 2 and UID 3 have a validator permit because their stake is at least 100; they remain miners until they commit weights.

| UID | Role | Hotkey | Permit | Active | Stake | Incentive | Emission | Last update |
|---|---|---|---|---|---|---|---|---|
| 0 | owner, validator | `5GF3jEu6xRgrUkK2ti7cAAxR8VRprGXyE8EmoEXm8FiTNVKR` | true | true | 32,601.149623182 | 0 | 145274429564 | 8792120 |
| 1 | validator | `5ECkZE4c6tPRJkYpmbhcz8zpPZP5VJsHAdhWFwt6r4Nx4w9k` | true | true | 555.393795792 | 0 | 2326394406 | 8792159 |
| 2 | miner, honest-ml | `5Cg4YoAX8QT3rZa2A2GmuzJKKpzRHSkyqKq6GdSxavDMBZRC` | true | false | 13,306.618047448 | 39985 | 90057531609 | 8745864 |
| 3 | miner, honest | `5ERu5mStPaBbGu3xRQitLbLpCRjhJweR3J5KSmSsZEReJeVb` | true | false | 5,586.287429672 | 25549 | 57543292361 | 8757091 |
| 4 | miner, lazy | `5ERayeSjyQXTxMaVJSCFySwjTRcMtjvGfiebsDDeh66A2tbh` | false | false | 0.000000000 | 0 | 0 | 8757095 |
| 5 | miner, copier | `5CDPNV5vJTBNz5jTQLLhQVV9sK8KN75vsbd7cXX4to9Wbcfq` | false | false | 0.000000000 | 0 | 0 | 8757099 |
| 6 | miner, poisoner | `5HRN3nCWwghCw5HuA3PzYKZrxw1uzakuTueN96qTvsWAhnjn` | false | false | 0.000000000 | 0 | 0 | 8757104 |

Validator stake at block 8792195, 2027-01-02 UTC: UID 0 `32,601.149623182` / (`32,601.149623182` + `555.393795792`) = **98.3%**. Yuma consensus therefore follows UID 0 weights. UID 1 runs the same open-source code with its own secret and EMA.

Revealed weights at this block are the epoch 131 row. Incentive 39985 / 25549 is the epoch 131 value (`39985/65535 ≈ 0.610`, `25549/65535 ≈ 0.390`).

| Validator | Weight UID 2 | Weight UID 3 |
|---|---|---|
| UID 0 | 0.8372939823687237 | 0.16270601763127635 |
| UID 1 | 0.766661597314023 | 0.233338402685977 |

UID 4–6 had weight 0 and incentive 0 at this block.

The separate `stake` field from the SDK `neurons` read reports `10,464.780472739` for UID 0 at the same block, which would give a 95.0% share. This page uses metagraph `total_stake` because it matches `btcli` and the validator rule in `sieve/chain.py`. Both values are in the snapshot file.

## Extrinsics

Commit-reveal is on. The live call is `SubtensorModule.commit_timelocked_mechanism_weights`. `last_update` moves at commit; the revealed weight row appears after the epoch boundary. Each id below was re-read from the block: signer matches the hotkey, event `TimelockedWeightsCommitted`, `ExtrinsicSuccess`.

Latest commits at this snapshot:

| UID | Extrinsic | Block | Call | Explorer |
|---|---|---|---|---|
| 0 | `8792120-0006` | 8792120 | `commit_timelocked_mechanism_weights` | [block 8792120](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8792120) |
| 1 | `8792159-0006` | 8792159 | `commit_timelocked_mechanism_weights` | [block 8792159](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8792159) |

First commits after the restart at block 8788427:

| UID | Extrinsic | Block | Explorer |
|---|---|---|---|
| 1 | `8788455-0006` | 8788455 | [block 8788455](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8788455) |
| 0 | `8788521-0007` | 8788521 | [block 8788521](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8788521) |

Final measured block: [8789584](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8789584). Snapshot block: [8792195](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8792195).

Polkadot.js testnet RPC: `wss://test.finney.opentensor.ai:443`.

## Self-check

No wallet is required.

```bash
export SSL_CERT_FILE=/etc/ssl/cert.pem
python3 scripts/show_testnet.py
```

`btcli` 11 rejects `--netuid`. The working form is:

```bash
btcli subnet metagraph 792 --network test
```

`taostats.io` does not index Bittensor testnet. `taostats.io/subnets/792` is mainnet and empty for this subnet.

## Sample round logs

Five scoring rounds from each validator after the final measured block, copied from the validator logs with paths removed:

- [`evidence/uid0_rounds.jsonl`](evidence/uid0_rounds.jsonl)
- [`evidence/uid1_rounds.jsonl`](evidence/uid1_rounds.jsonl)

Each line is one round: block, per-UID score, reason, EMA, and the weight vector that round would set. UID 2 scores above UID 3 on these samples. Lazy scores 0. Copier scores 0 with reason `unknown_id` after the first replay window.

## Measured result

Restart at block 8788427. Each row is the first sample after that epoch's weights were revealed on both validators. Incentive is the raw u16 chain value. UID 4–6 incentive and weights stayed 0 in all three epochs.

| Epoch | Observed block | UID 0 weight (2 / 3) | UID 1 weight (2 / 3) | Incentive (2 / 3) |
|---|---|---|---|---|
| 122 | 8788864 | 0.804 / 0.196 | 0.729 / 0.271 | 38803 / 26731 |
| 123 | 8789225 | 0.880 / 0.120 | 0.888 / 0.112 | 52058 / 13476 |
| 124 | 8789584 | 0.805 / 0.195 | 0.793 / 0.207 | 57681 / 7853 |

Read-back at block 8792197 matched the snapshot weights. First post-restart commits: UID1 `8788455-0006`, owner `8788521-0007`.

## Limitations of this testnet deployment

- The two validators and miners UID 4–6 still run on one Mac operated by the subnet owner. UID 2 and UID 3 run on a public VPS. The 5 miner hotkeys still share one coldkey. This demonstrates incentive mechanics, not decentralization.
- As of 2027-01-01 UTC, UID 2 and UID 3 advertise a public IPv4 axon. UID 4–6 still advertise a private LAN address, so outside validators cannot query those three. Third-party miners can register and serve their own public axon (see README, "Run a miner").
- The owner validator held 98.3% of validator stake at block 8792195, 2027-01-02 UTC, so Yuma consensus follows its weights. UID1 runs the same open-source code independently (own secret, own EMA); its UID 2 weight differed from UID0 by 0.0663 on average and 0.1826 at most over 10 first-reveal samples in epochs 122–131.
- After the restart at block 8788427, UID 1 scored the copier (UID 5) 0.5776 on the first round, then `unknown_id` 0. Later revealed weights on UID 5 stayed 0.
- A validator with stake can still relay a challenge to another miner. The 100 alpha floor and the loss of the miner role after a weight commit are the only brakes.
- Live rounds mix share 0.5 from a validator-local pool with hidden labels; the rest stays taskgen v3. On that mix, 500 rounds, honest-ml 0.6980, honest-a 0.5435, honest-b 0.4730, memorizer v2 0.2500. The v3 generator remains public: a solver that reads `sieve/taskgen.py` scores 0.9995 on v3 rounds; honest-a scores 0.9152. The pool is reused, one model generated it, and a different validator pool yields different weights. Numbers: `docs/limit_measures.json`.
- Gold keep is the first clean record of each duplicate cluster in the shuffled batch. Weights follow `EMA^p` with p = 5, and identical keep-sets are logged rather than merged. Copies of a weaker miner lose to one stronger miner; copies of the strongest miner still split. On seed `sieve-limit-v1`, 500 rounds, last-250-round mean, one honest-b beside one honest-a receives share 0.1227; two honest-b copies receive 0.2236; five receive 0.4146. Keeping half of the poison rows after an otherwise honest-a answer scored 0.4189 over 500 rounds on 2026-12-30 UTC. The validator queries miners one after another, each with a 12 second timeout. Numbers: `docs/limit_measures.json`.
- Testnet only. taostats does not index testnet; verify with `btcli subnet metagraph 792 --network test`.
