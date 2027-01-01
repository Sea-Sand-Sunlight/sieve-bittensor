# STATUS

Testnet snapshot of Sieve, NetUID 792, at block 8765583, 2026-12-29 UTC. Raw values: [`docs/snapshot_8765583.json`](docs/snapshot_8765583.json). Axon IP addresses are omitted.

The measurement on commit `54bf062` passed over epochs 55, 56, and 57. Incentive follows the owner validator UID 0, which held 97.4% of validator stake at block 8765583, 2026-12-29 UTC. This page is the public metagraph and extrinsic record.

## Metagraph at block 8765583, 2026-12-29 UTC

Stake is the metagraph `total_stake`, the same column `btcli subnet metagraph` prints and `metagraph_total_stake` in `show_testnet.py`. Incentive is the raw u16 chain value. Emission is the raw chain integer. Miners can show `active=false` because they do not set weights. UID 2 and UID 3 have a validator permit because their stake is at least 100; they remain miners until they commit weights.

| UID | Role | Hotkey | Permit | Active | Stake | Incentive | Emission | Last update |
|---|---|---|---|---|---|---|---|---|
| 0 | owner, validator | `5GF3jEu6xRgrUkK2ti7cAAxR8VRprGXyE8EmoEXm8FiTNVKR` | true | true | 17,065.911330483 | 0 | 143830414517 | 8765561 |
| 1 | validator | `5ECkZE4c6tPRJkYpmbhcz8zpPZP5VJsHAdhWFwt6r4Nx4w9k` | true | true | 449.396304179 | 0 | 3770409453 | 8765493 |
| 2 | miner, honest-a | `5Cg4YoAX8QT3rZa2A2GmuzJKKpzRHSkyqKq6GdSxavDMBZRC` | true | false | 6,584.767046704 | 39382 | 88698845334 | 8745864 |
| 3 | miner, honest-b | `5ERu5mStPaBbGu3xRQitLbLpCRjhJweR3J5KSmSsZEReJeVb` | true | false | 1,385.677451456 | 26152 | 58901978636 | 8757091 |
| 4 | miner, lazy | `5ERayeSjyQXTxMaVJSCFySwjTRcMtjvGfiebsDDeh66A2tbh` | false | false | 0.000000000 | 0 | 0 | 8757095 |
| 5 | miner, copier | `5CDPNV5vJTBNz5jTQLLhQVV9sK8KN75vsbd7cXX4to9Wbcfq` | false | false | 0.000000000 | 0 | 0 | 8757099 |
| 6 | miner, poisoner | `5HRN3nCWwghCw5HuA3PzYKZrxw1uzakuTueN96qTvsWAhnjn` | false | false | 0.000000000 | 0 | 0 | 8757104 |

Validator stake at block 8765583, 2026-12-29 UTC: UID 0 `17,065.911330483` / (`17,065.911330483` + `449.396304179`) = **97.4%**. Yuma consensus therefore follows UID 0 weights. UID 1 runs the same open-source code with its own secret and EMA.

Revealed weights at this block are still the epoch 57 row. Incentive 39382 / 26152 is the epoch 57 value (`39382/65535 ≈ 0.601`, `26152/65535 ≈ 0.399`).

| Validator | Weight UID 2 | Weight UID 3 |
|---|---|---|
| UID 0 | 0.589375326006799 | 0.4106246739932011 |
| UID 1 | 0.5901183208168999 | 0.4098816791831001 |

UID 4–6 had weight 0 and incentive 0 at this block.

The separate `stake` field from the SDK `neurons` read reports `4,157.528821547` for UID 0 at the same block, which would give a 90.2% share. This page uses metagraph `total_stake` because it matches `btcli` and the validator rule in `sieve/chain.py`. Both values are in the snapshot file.

## Extrinsics

Commit-reveal is on. The live call is `SubtensorModule.commit_timelocked_mechanism_weights`. `last_update` moves at commit; the revealed weight row appears after the epoch boundary. Each id below was re-read from the block: signer matches the hotkey, event `TimelockedWeightsCommitted`, `ExtrinsicSuccess`.

Latest commits at this snapshot:

| UID | Extrinsic | Block | Call | Explorer |
|---|---|---|---|---|
| 0 | `8765561-0006` | 8765561 | `commit_timelocked_mechanism_weights` | [block 8765561](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8765561) |
| 1 | `8765493-0006` | 8765493 | `commit_timelocked_mechanism_weights` | [block 8765493](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8765493) |

First commits after the restart at block 8764633:

| UID | Extrinsic | Block | Explorer |
|---|---|---|---|
| 0 | `8764643-0006` | 8764643 | [block 8764643](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8764643) |
| 1 | `8764678-0008` | 8764678 | [block 8764678](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8764678) |

Final measured block: [8765466](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8765466). Snapshot block: [8765583](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8765583).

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

Each line is one round: block, per-UID score, reason, EMA, and the weight vector that round would set. Honest-a (UID 2) scores above honest-b (UID 3). Lazy and poisoner score 0. Copier scores 0 with reason `unknown_id` after the first replay window.

## Measured result

Restart at block 8764633. Each row is the first sample after that epoch's weights were revealed. Incentive is the raw u16 chain value. UID 4–6 incentive stayed 0 in all three epochs. Their weights were 0 except in epoch 55, where UID 1 gave the copier (UID 5) about 0.002.

| Epoch | Observed block | UID 0 weight (2 / 3) | UID 1 weight (2 / 3) | Incentive (2 / 3) |
|---|---|---|---|---|
| 55 | 8764747 | 0.596 / 0.404 | 0.595 / 0.403 | 36307 / 29227 |
| 56 | 8765114 | 0.601 / 0.399 | 0.591 / 0.409 | 39037 / 26497 |
| 57 | 8765466 | 0.589 / 0.411 | 0.590 / 0.410 | 39382 / 26152 |

Read-back at block 8765521 matched epoch 57. First post-restart commits: owner `8764643-0006`, UID1 `8764678-0008`.

Simulation honest-a share of honest-a + honest-b is 0.9152 / (0.9152 + 0.6170) = 0.597. Chain epoch 57 honest-a weight is 0.589 on UID 0 and 0.590 on UID 1.

## Limitations of this testnet deployment

- The two validators and miners UID 4–6 still run on one Mac operated by the subnet owner. UID 2 and UID 3 run on a public VPS. The 5 miner hotkeys still share one coldkey. This demonstrates incentive mechanics, not decentralization.
- As of 2027-01-01 UTC, UID 2 and UID 3 advertise a public IPv4 axon. UID 4–6 still advertise a private LAN address, so outside validators cannot query those three. Third-party miners can register and serve their own public axon (see README, "Run a miner").
- The owner validator held 97.4% of validator stake at block 8765583, 2026-12-29 UTC, so Yuma consensus follows its weights. UID1 runs the same open-source code independently (own secret, own EMA); its honest-a weight differed from UID0 by 0.0054 on average and 0.0105 at most over 69 samples in the measured window.
- A validator with stake can still relay a challenge to another miner. The 100 alpha floor and the loss of the miner role after a weight commit are the only brakes.
- The task generator is public, and its labels are a deterministic function of record text. A generator-aware solver that reads `sieve/taskgen.py` scores 0.9995 (500 rounds); the constant-free reference miner scores 0.9152; an entity-aware variant without generator constants scores 0.9267. Any public synthetic generator admits such a spec-optimal solver. Trivial and cheating strategies (keep-all, drop-all, random, copier, poisoner) stay at or below 0.0989. Roadmap: rounds drawn from real corpora with hidden labels, model-generated paraphrases, rotating transformation families, a human-audited sample set.
- Gold keep is the first clean record of each duplicate cluster in the shuffled batch. Weights follow EMA in proportion, and identical keep-sets are logged rather than merged. From the recorded simulation means, one honest-b beside one honest-a receives share 0.4027; two honest-b copies receive 0.5742; five receive 0.7712. Keeping half of the poison rows after an otherwise honest-a answer scored 0.4189 over 500 rounds on 2026-12-30 UTC. The validator queries miners one after another, each with a 12 second timeout. Numbers: `docs/limit_measures.json`.
- Testnet only. taostats does not index testnet; verify with `btcli subnet metagraph 792 --network test`.
