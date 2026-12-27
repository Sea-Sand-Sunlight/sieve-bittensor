# Sieve

Track 1 subnet for the 2026 Bittensor Global Hackathon: miners curate public records; validators score uniqueness, poison filtering, and delayed gold labels.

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

Chain reads on this Mac need `export SSL_CERT_FILE=/etc/ssl/cert.pem` when using the Python.org interpreter. Localnet notes: `docs/LOCALNET.md`. Incentive: `docs/INCENTIVE.md`. Pitch: `docs/PITCH.md`. Demo shot list: `docs/DEMO.md`. Testnet: `docs/TESTNET.md`. HackQuest paste text: `docs/SUBMIT.md`.

HTTP miner / validator (local, no chain):

```bash
python3 neurons/miner.py --port 8091 --strategy honest
python3 neurons/validator.py --miner http://127.0.0.1:8091
```

Testnet miner / validator for NetUID 792:

```bash
python3 neurons/miner.py --network test --netuid 792 --port 8091 --strategy honest
python3 neurons/validator.py --network test --netuid 792 --miner http://127.0.0.1:8091 --loop
```

Public read of the live subnet, no wallet:

```bash
python3 scripts/show_testnet.py
```

## Layout

- `sieve/incentive.py` — scoring, copy penalty, EMA
- `sieve/miner_logic.py` — honest / lazy / poisoner / copier
- `neurons/miner.py`, `neurons/validator.py` — local and testnet processes
- `scripts/show_testnet.py` — public read of NetUID 792
- `docs/INCENTIVE.md`, `docs/PITCH.md`, `docs/DEMO.md`, `docs/TESTNET.md`, `docs/SUBMIT.md`

## Disclosure

New code for this hackathon. No code copied from other trees in the parent repository.

## License

MIT. See `LICENSE`.
