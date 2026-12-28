# Sieve · data-curation subnet · NetUID 792

Sieve is a Track 1 subnet for the 2026 Bittensor Global Hackathon. Miners keep one copy of each unique public record and drop near-duplicates, junk, and poisoned rows. Validators generate a fresh labelled batch per miner, score the answers, and set weights.

**Live testnet NetUID: `792`.** Localnet id `2` is not the submission id.

## What to run on a Mac

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python3 -m unittest discover -s tests -v
python3 -m sieve.sim
python3 scripts/local_http_demo.py
```

Local simulation (8 rounds, measured 28/12/2026): honest EMA ≈ 0.825; honest exact-hash ≈ 0.674; random ≈ 0.095; lazy, drop-all, copier, and poisoner 0. These are local numbers, not a testnet score.

Live testnet (28/12/2026, epochs 36–38): two validators scored five miners. Honest ranked above honest-b in both UID 1 weights and on-chain incentive, while lazy, copier, and poisoner received 0. Details: `docs/TESTNET.md`.

Chain reads on this Mac need `export SSL_CERT_FILE=/etc/ssl/cert.pem` when using the Python.org interpreter. Localnet notes: `docs/LOCALNET.md`. Incentive: `docs/INCENTIVE.md`. Pitch: `docs/PITCH.md`. Demo shot list: `docs/DEMO.md`. Testnet: `docs/TESTNET.md`.

HTTP miner / validator (local, no chain). Miners require `btauth/1` from a permitted validator hotkey:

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
