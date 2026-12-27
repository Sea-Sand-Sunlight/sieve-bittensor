# Testnet

Live subnet: **NetUID 792** on Bittensor testnet. Owner registered and started the subnet on 26/12/2026. Localnet id `2` is a different chain.

## Public read

```bash
export SSL_CERT_FILE=/etc/ssl/cert.pem
python3 scripts/show_testnet.py
```

No wallet, password, or mnemonic is required for that read.

## Neurons

| UID | Role | Hotkey |
|---|---|---|
| 0 | owner | `5GF3jEu6xRgrUkK2ti7cAAxR8VRprGXyE8EmoEXm8FiTNVKR` |
| 1 | validator | `5ECkZE4c6tPRJkYpmbhcz8zpPZP5VJsHAdhWFwt6r4Nx4w9k` |
| 2 | miner | `5Cg4YoAX8QT3rZa2A2GmuzJKKpzRHSkyqKq6GdSxavDMBZRC` |

The validator scores the HTTP miner and sets weights on NetUID 792. Axon records currently advertise a LAN address for the Mac that runs the demo. The working loop on that Mac queries `http://127.0.0.1:8091`.

## Run

```bash
python3 neurons/miner.py --network test --netuid 792 --port 8091 --strategy honest
python3 neurons/validator.py --network test --netuid 792 --miner http://127.0.0.1:8091 --loop
```

Wallet files stay outside this repo. Do not paste a password or mnemonic into an issue or a form.
