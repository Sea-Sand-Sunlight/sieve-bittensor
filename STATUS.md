# STATUS

R2c passed on commit `1dc6176`. Epochs 55, 56, and 57 on 29/12/2026. The full metagraph table and extrinsic links wait for R3.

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
