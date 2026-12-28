# Testnet

Live subnet: **NetUID 792** on Bittensor testnet. Owner registered and started the subnet on 26/12/2026. Localnet id `2` is a different chain.

## Public read

```bash
export SSL_CERT_FILE=/etc/ssl/cert.pem
python3 scripts/show_testnet.py
```

No wallet, password, or mnemonic is required for that read. `taostats.io/subnets/792` shows mainnet and is empty for this subnet. Use the command above or:

```bash
btcli subnet metagraph --netuid 792 --network test
```

## Neurons

| UID | Role | Hotkey |
|---|---|---|
| 0 | owner | `5GF3jEu6xRgrUkK2ti7cAAxR8VRprGXyE8EmoEXm8FiTNVKR` |
| 1 | validator | `5ECkZE4c6tPRJkYpmbhcz8zpPZP5VJsHAdhWFwt6r4Nx4w9k` |
| 2 | miner | `5Cg4YoAX8QT3rZa2A2GmuzJKKpzRHSkyqKq6GdSxavDMBZRC` |

UID 2 `active=false` is expected: miners do not set weights, and `active` tracks weight updates. Axon records currently advertise a LAN address. The validator on that Mac discovers axon endpoints from the metagraph and scores over HTTP with `btauth/1`.

## Run

```bash
python3 neurons/miner.py --network test --netuid 792 --port 8091 --strategy honest --wallet sieve-miner --hotkey default
python3 neurons/validator.py --network test --netuid 792 --loop --wallet sieve-validator --hotkey default
```

Wallet files stay outside this repo. Do not paste a password or mnemonic into an issue or a form.
