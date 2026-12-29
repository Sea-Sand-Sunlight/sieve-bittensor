# Testnet

Live subnet: **NetUID 792** on Bittensor testnet. Owner registered and started the subnet on 26/12/2026. Localnet id `2` is a different chain.

## Public read

```bash
export SSL_CERT_FILE=/etc/ssl/cert.pem
python3 scripts/show_testnet.py
```

No wallet, password, or mnemonic is required for that read. `taostats.io/subnets/792` shows mainnet and is empty for this subnet. Use the command above or:

```bash
btcli subnet metagraph 792 --network test
```

`btcli` 11 rejects `--netuid`. The older form named on the task sheet is `btcli subnet metagraph --netuid 792 --network test`.

## Neurons

| UID | Role | Strategy | Hotkey |
|---|---|---|---|
| 0 | owner, second validator | — | `5GF3jEu6xRgrUkK2ti7cAAxR8VRprGXyE8EmoEXm8FiTNVKR` |
| 1 | validator | — | `5ECkZE4c6tPRJkYpmbhcz8zpPZP5VJsHAdhWFwt6r4Nx4w9k` |
| 2 | miner | honest | `5Cg4YoAX8QT3rZa2A2GmuzJKKpzRHSkyqKq6GdSxavDMBZRC` |
| 3 | miner | honest-b | `5ERu5mStPaBbGu3xRQitLbLpCRjhJweR3J5KSmSsZEReJeVb` |
| 4 | miner | lazy | `5ERayeSjyQXTxMaVJSCFySwjTRcMtjvGfiebsDDeh66A2tbh` |
| 5 | miner | copier | `5CDPNV5vJTBNz5jTQLLhQVV9sK8KN75vsbd7cXX4to9Wbcfq` |
| 6 | miner | poisoner | `5HRN3nCWwghCw5HuA3PzYKZrxw1uzakuTueN96qTvsWAhnjn` |

Miners do not set weights. `active` only tracks recent weight updates or registration, so a miner can show `active=false` while it is being scored. Axon records currently advertise a LAN address. The validators on that Mac discover axon endpoints from the metagraph and score over HTTP with `btauth/1`. The on-chain subnet identity is `Sieve` and links to this repository.

## Measured result

R2c, three consecutive epochs on 29/12/2026 after the taskgen v3 restart. Incentive is the raw u16 chain value. UIDs 4–6 stayed at 0. Full metagraph at block 8765583, extrinsic ids, and sample round logs: `STATUS.md`.

| Epoch | Block | UID 0 weight (2 / 3) | UID 1 weight (2 / 3) | Incentive (2 / 3) |
|---|---|---|---|---|
| 55 | 8764761 | 0.596 / 0.404 | 0.595 / 0.403 | 36307 / 29227 |
| 56 | 8765103 | 0.596 / 0.404 | 0.595 / 0.403 | 39037 / 26497 |
| 57 | 8765466 | 0.589 / 0.411 | 0.590 / 0.410 | 39382 / 26152 |

R2 baseline on 28/12/2026, before taskgen v3, UID 1 weights: epoch 36 block 8757905 0.559 / 0.441 incentive 37493 / 28041; epoch 37 block 8758268 0.580 / 0.420 incentive 37319 / 28215; epoch 38 block 8758640 0.573 / 0.427 incentive 37262 / 28272.

Weights use commit-reveal, so a new weight row appears on chain after the epoch boundary. The incentive shown for an epoch was computed from the weights revealed before that boundary.

## Run

```bash
python3 neurons/miner.py --network test --netuid 792 --port 8091 --strategy honest --wallet sieve-miner --hotkey default
python3 neurons/validator.py --network test --netuid 792 --loop --wallet sieve-validator --hotkey default
```

Miner strategies: `honest`, `honest-b`, `lazy`, `copier`, `poisoner`. A second validator on the same machine needs its own `--ema-path` and `--log-path`.

Wallet files stay outside this repo. Do not paste a password or mnemonic into an issue or a form.
