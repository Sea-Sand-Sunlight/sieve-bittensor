# Testnet

Live subnet: **NetUID 792** on Bittensor testnet. Owner registered and started the subnet on 2026-12-26 UTC. Localnet id `2` is a different chain.

## Public read

```bash
export SSL_CERT_FILE=/etc/ssl/cert.pem
python3 scripts/show_testnet.py
```

No wallet, password, or mnemonic is required for that read. `taostats.io/subnets/792` shows mainnet and is empty for this subnet. Use the command above or:

```bash
btcli subnet metagraph 792 --network test
```

`btcli` 11 rejects `--netuid`.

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

Miners do not set weights. `active` only tracks recent weight updates or registration, so a miner can show `active=false` while it is being scored. As of 2027-01-01 UTC, UID 2 and UID 3 advertise a public IPv4 axon; UID 4–6 still advertise a LAN address. The validators on the Mac discover axon endpoints from the metagraph and score over HTTP with `btauth/1`. The on-chain subnet identity is `Sieve` and links to this repository.

## Measured result

Three consecutive epochs on 2026-12-29 UTC after the taskgen v3 restart. Each row is the first sample after that epoch's weights were revealed. Incentive is the raw u16 chain value. UID 4–6 incentive stayed 0 in all three epochs. Their weights were 0 except in epoch 55, where UID 1 gave the copier (UID 5) about 0.002. Full metagraph at block 8765583, 2026-12-29 UTC, extrinsic ids, and sample round logs: `STATUS.md`.

| Epoch | Observed block | UID 0 weight (2 / 3) | UID 1 weight (2 / 3) | Incentive (2 / 3) |
|---|---|---|---|---|
| 55 | 8764747 | 0.596 / 0.404 | 0.595 / 0.403 | 36307 / 29227 |
| 56 | 8765114 | 0.601 / 0.399 | 0.591 / 0.409 | 39037 / 26497 |
| 57 | 8765466 | 0.589 / 0.411 | 0.590 / 0.410 | 39382 / 26152 |

Weights use commit-reveal, so a new weight row appears on chain after the epoch boundary. The incentive shown for an epoch was computed from the weights revealed before that boundary.

## Run

```bash
python3 neurons/miner.py --network test --netuid 792 --port 8091 --strategy honest --wallet sieve-miner --hotkey default
python3 neurons/validator.py --network test --netuid 792 --loop --wallet sieve-validator --hotkey default
```

Miner strategies: `honest`, `honest-b`, `lazy`, `copier`, `poisoner`. A second validator on the same machine needs its own `--ema-path` and `--log-path`.

Wallet files stay outside this repo. Do not paste a password or mnemonic into an issue or a form.
