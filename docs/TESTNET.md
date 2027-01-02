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
| 2 | miner | honest-ml | `5Cg4YoAX8QT3rZa2A2GmuzJKKpzRHSkyqKq6GdSxavDMBZRC` |
| 3 | miner | honest | `5ERu5mStPaBbGu3xRQitLbLpCRjhJweR3J5KSmSsZEReJeVb` |
| 4 | miner | lazy | `5ERayeSjyQXTxMaVJSCFySwjTRcMtjvGfiebsDDeh66A2tbh` |
| 5 | miner | copier | `5CDPNV5vJTBNz5jTQLLhQVV9sK8KN75vsbd7cXX4to9Wbcfq` |
| 6 | miner | poisoner | `5HRN3nCWwghCw5HuA3PzYKZrxw1uzakuTueN96qTvsWAhnjn` |

Miners do not set weights. `active` only tracks recent weight updates or registration, so a miner can show `active=false` while it is being scored. As of 2027-01-01 UTC, UID 2 and UID 3 advertise a public IPv4 axon; UID 4–6 still advertise a LAN address. The validators on the Mac discover axon endpoints from the metagraph and score over HTTP with `btauth/1`. The on-chain subnet identity is `Sieve` and links to this repository.

## Measured result

Three consecutive epochs on 2027-01-01 UTC after the restart with live hard-share 0.5 and `WEIGHT_POWER` 5. Each row is the first sample after that epoch's weights were revealed on both validators. Incentive is the raw u16 chain value. UID 4–6 incentive and weights stayed 0 in all three epochs. Full metagraph at block 8792195, 2027-01-02 UTC, extrinsic ids, and sample round logs: `STATUS.md`.

| Epoch | Observed block | UID 0 weight (2 / 3) | UID 1 weight (2 / 3) | Incentive (2 / 3) |
|---|---|---|---|---|
| 122 | 8788864 | 0.804 / 0.196 | 0.729 / 0.271 | 38803 / 26731 |
| 123 | 8789225 | 0.880 / 0.120 | 0.888 / 0.112 | 52058 / 13476 |
| 124 | 8789584 | 0.805 / 0.195 | 0.793 / 0.207 | 57681 / 7853 |

Weights use commit-reveal, so a new weight row appears on chain after the epoch boundary. The incentive shown for an epoch was computed from the weights revealed before that boundary. Across epochs 122–131, UID 0 and UID 1 weights on UID 2 differed by 0.0663 on average and 0.1826 at most.

## Run

```bash
python3 neurons/miner.py --network test --netuid 792 --port 8091 --strategy honest --wallet sieve-miner --hotkey default
python3 neurons/validator.py --network test --netuid 792 --loop --wallet sieve-validator --hotkey default
```

Miner strategies: `honest`, `honest-ml`, `honest-b`, `lazy`, `copier`, `poisoner`. A second validator on the same machine needs its own `--ema-path` and `--log-path`.

Wallet files stay outside this repo. Do not paste a password or mnemonic into an issue or a form.
