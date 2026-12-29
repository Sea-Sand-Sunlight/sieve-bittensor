# Sieve · data-curation subnet · NetUID 792

Sieve is a Track 1 subnet for the 2026 Bittensor Global Hackathon. Miners keep one copy of each unique public record and drop near-duplicates, junk, and poisoned rows. Validators generate a fresh labelled batch per miner, score the answers, and set weights.

**Live testnet NetUID: `792`.** Localnet id `2` is not the submission id.

## What to run on a Mac

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python3 -m unittest discover -s tests -v
python3 -m sieve.sim --gate
python3 scripts/local_http_demo.py
```

Local simulation (500 rounds, measured 29/12/2026): honest-a 0.9152; honest-b 0.6170; entity 0.9267; memorizer v2 0.9995; random 0.0989; keep-all, drop-all, and poisoner 0. These are local numbers, not a testnet score. Gate print: `XANH` or `ĐỎ` per condition. Archive: `out/sim/<hash>_<UTC>/`.

Live testnet (28/12/2026, epochs 36–38): two validators scored five miners. Honest ranked above honest-b in both UID 1 weights and on-chain incentive, while lazy, copier, and poisoner received 0. Details: `docs/TESTNET.md`.

Chain reads on this Mac need `export SSL_CERT_FILE=/etc/ssl/cert.pem` when using the Python.org interpreter. Localnet notes: `docs/LOCALNET.md`. Incentive: `docs/INCENTIVE.md`. Pitch: `docs/PITCH.md`. Demo shot list: `docs/DEMO.md`. Testnet: `docs/TESTNET.md`.

A hotkey is a validator when it has a validator permit, at least 100 total stake (`--min-validator-stake`), and `last_update > block_at_registration`, meaning it has set weights since registering. Miners and validators share this one rule. A new validator first burns its weight to UID 0 once and waits 120 seconds before querying miners. The standard Bittensor template instead drops any miner with a permit and more than `vpermit_tao_limit` (4096) stake, which would exclude staked miners.

HTTP miner / validator (local, no chain). Miners require `btauth/1` from a validator hotkey:

```bash
python3 neurons/miner.py --port 8091 --strategy honest
python3 neurons/validator.py --miner http://127.0.0.1:8091
```

Testnet miner / validator for NetUID 792. Wallet files stay outside this repo:

```bash
python3 neurons/miner.py --network test --netuid 792 --port 8091 --strategy honest --wallet sieve-miner --hotkey default
python3 neurons/validator.py --network test --netuid 792 --loop --wallet sieve-validator --hotkey default
```

Public read of the live subnet, no wallet:

```bash
python3 scripts/show_testnet.py
```

`taostats.io` does not index Bittensor testnet. Use the command above or `btcli subnet metagraph --netuid 792 --network test`.

## Layout

- `sieve/taskgen.py` — validator-side batch generator; labels never go on the wire
- `sieve/incentive.py` — duplicate F1, poison F1, EMA, burn on all-zero
- `sieve/miner_logic.py` — honest / honest-b / lazy / poisoner / copier
- `sieve/auth.py` — `btauth/1` sign and verify
- `neurons/miner.py`, `neurons/validator.py` — local and testnet processes
- `scripts/show_testnet.py` — public read of NetUID 792
- `docs/INCENTIVE.md`, `docs/PITCH.md`, `docs/DEMO.md`, `docs/TESTNET.md`

## Disclosure

New code for this hackathon.

## License

MIT. See `LICENSE`.
