# STATUS

Live testnet snapshot of Sieve, NetUID 792, at block **8765583** on 29/12/2026. Axon IP addresses are omitted.

R2c passed on commit `1dc6176` (epochs 55, 56, and 57). Incentive follows the owner validator UID 0, which holds 90.2% of validator stake on this subnet. This page is the public metagraph and extrinsic record. It is not a submission.

## Metagraph at block 8765583

Stake is the subnet alpha stake from the `neurons` read (`show_testnet.py`). Incentive is the raw u16 chain value. Emission is the raw chain integer. Miners can show `active=false` because they do not set weights. UID 2 and UID 3 have a validator permit because their stake is at least 100; they remain miners until they commit weights.

| UID | Role | Hotkey | Permit | Active | Stake (α) | Incentive | Emission | Last update |
|---|---|---|---|---|---|---|---|---|
| 0 | owner, validator | `5GF3jEu6xRgrUkK2ti7cAAxR8VRprGXyE8EmoEXm8FiTNVKR` | true | true | 4,157.528821547 | 0 | 143830414517 | 8765561 |
| 1 | validator | `5ECkZE4c6tPRJkYpmbhcz8zpPZP5VJsHAdhWFwt6r4Nx4w9k` | true | true | 449.396304179 | 0 | 3770409453 | 8765493 |
| 2 | miner, honest-a | `5Cg4YoAX8QT3rZa2A2GmuzJKKpzRHSkyqKq6GdSxavDMBZRC` | true | false | 6,584.767046704 | 39382 | 88698845334 | 8745864 |
| 3 | miner, honest-b | `5ERu5mStPaBbGu3xRQitLbLpCRjhJweR3J5KSmSsZEReJeVb` | true | false | 1,385.677451456 | 26152 | 58901978636 | 8757091 |
| 4 | miner, lazy | `5ERayeSjyQXTxMaVJSCFySwjTRcMtjvGfiebsDDeh66A2tbh` | false | false | 0.000000000 | 0 | 0 | 8757095 |
| 5 | miner, copier | `5CDPNV5vJTBNz5jTQLLhQVV9sK8KN75vsbd7cXX4to9Wbcfq` | false | false | 0.000000000 | 0 | 0 | 8757099 |
| 6 | miner, poisoner | `5HRN3nCWwghCw5HuA3PzYKZrxw1uzakuTueN96qTvsWAhnjn` | false | false | 0.000000000 | 0 | 0 | 8757104 |

Validator stake on this subnet: UID 0 `4,157.528821547` / (`4,157.528821547` + `449.396304179`) = **90.2%**. Yuma consensus therefore follows UID 0 weights. UID 1 runs the same open-source code with its own secret and EMA.

Revealed weights at this block are still the epoch 57 row. Incentive 39382 / 26152 is the epoch 57 value (`39382/65535 ≈ 0.601`, `26152/65535 ≈ 0.399`).

| Validator | Weight UID 2 | Weight UID 3 |
|---|---|---|
| UID 0 | 0.589375326006799 | 0.4106246739932011 |
| UID 1 | 0.5901183208168999 | 0.4098816791831001 |

UID 4–6 weight and incentive stayed 0.

`btcli` 11 default view at a nearby block printed UID 0 stake `17,065.911330483`. That column is not the subnet alpha stake in the table above. Compare incentive, last update, permits, and UID 1–6 stake. UID 0 subnet stake for this snapshot is `4,157.528821547`.

## Extrinsics

Commit-reveal is on. The live call is `SubtensorModule.commit_timelocked_mechanism_weights`. `last_update` moves at commit; the revealed weight row appears after the epoch boundary. Each id below was re-read from the block: signer matches the hotkey, event `TimelockedWeightsCommitted`, `ExtrinsicSuccess`.

Latest commits at this snapshot:

| UID | Extrinsic | Block | Call | Explorer |
|---|---|---|---|---|
| 0 | `8765561-0006` | 8765561 | `commit_timelocked_mechanism_weights` | [block 8765561](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8765561) |
| 1 | `8765493-0006` | 8765493 | `commit_timelocked_mechanism_weights` | [block 8765493](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8765493) |

First commits after the R2c restart at block 8764633:

| UID | Extrinsic | Block | Explorer |
|---|---|---|---|
| 0 | `8764643-0006` | 8764643 | [block 8764643](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8764643) |
| 1 | `8764678-0008` | 8764678 | [block 8764678](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8764678) |

R2c gate block: [8765466](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8765466). Snapshot block: [8765583](https://polkadot.js.org/apps/?rpc=wss://test.finney.opentensor.ai:443#/explorer/query/8765583).

Polkadot.js testnet RPC: `wss://test.finney.opentensor.ai:443`.

## Self-check

No wallet is required.

```bash
export SSL_CERT_FILE=/etc/ssl/cert.pem
python3 scripts/show_testnet.py
```

The task sheet names this `btcli` form:

```bash
btcli subnet metagraph --netuid 792 --network test
```

`btcli` 11 rejects `--netuid`. The working form is:

```bash
btcli subnet metagraph 792 --network test
```

`btcli --json` includes axon records. Do not paste those IP fields.

`taostats.io` does not index Bittensor testnet. `taostats.io/subnets/792` is mainnet and empty for this subnet.

## Sample round logs

Five live scoring rounds from each validator after the R2c gate, copied from the validator logs with paths removed:

- [`evidence/uid0_rounds.jsonl`](evidence/uid0_rounds.jsonl)
- [`evidence/uid1_rounds.jsonl`](evidence/uid1_rounds.jsonl)

Each line is one round: block, per-UID score, reason, EMA, and the weight vector that round would set. Honest-a (UID 2) scores above honest-b (UID 3). Lazy and poisoner score 0. Copier scores 0 with reason `unknown_id` after the first replay window.

## R2c measured result

Restart at block 8764633. Weights below are the revealed rows. Incentive is the raw u16 chain value. UIDs 4–6 stayed at weight 0 and incentive 0.

| Epoch | Block | UID 0 weight (2 / 3) | UID 1 weight (2 / 3) | Incentive (2 / 3) |
|---|---|---|---|---|
| 55 | 8764761 | 0.596 / 0.404 | 0.595 / 0.403 | 36307 / 29227 |
| 56 | 8765103 | 0.596 / 0.404 | 0.595 / 0.403 | 39037 / 26497 |
| 57 | 8765466 | 0.589 / 0.411 | 0.590 / 0.410 | 39382 / 26152 |

Read-back at block 8765521 matched epoch 57. First post-restart commits: owner `8764643-0006`, UID1 `8764678-0008`.

Simulation honest-a share of honest-a + honest-b is 0.9152 / (0.9152 + 0.6170) = 0.597. Chain epoch 57 honest-a weight is 0.589 on UID 0 and 0.590 on UID 1.

## Limitations of this testnet deployment

- All 7 neurons (2 validators, 5 miners) run on one machine operated by the subnet owner; the 5 miner hotkeys share one coldkey. This demonstrates incentive mechanics, not decentralization.
- Miner axons advertise a private LAN address, so outside validators cannot query them. Third-party miners can register and serve their own public axon (see README, "Run a miner").
- The owner validator holds 90.2% of validator stake at block 8765466, so Yuma consensus follows its weights. UID1 runs the same open-source code independently (own secret, own EMA) and agrees within 0.005 on average per sample, max 0.010, across the R2c window.
- A validator with stake can still relay a challenge to another miner. The 100 alpha floor and the loss of the miner role after a weight commit are the only brakes.
- The task generator is public, and its labels are a deterministic function of record text. A generator-aware solver that reads `sieve/taskgen.py` scores 0.9995 (500 rounds); the constant-free reference miner scores 0.9152; an entity-aware variant without generator constants scores 0.9267. Any public synthetic generator admits such a spec-optimal solver. Trivial and cheating strategies (keep-all, drop-all, random, copier, poisoner) stay at or below 0.0989. Roadmap: rounds drawn from real corpora with hidden labels, model-generated paraphrases, rotating transformation families, a human-audited sample set.
- Testnet only. taostats does not index testnet; verify with `btcli subnet metagraph --netuid 792 --network test`.
