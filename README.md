# Sieve

Track 1 subnet for the 2026 Bittensor Global Hackathon: miners curate public records; validators score uniqueness, poison filtering, and delayed gold labels.

This tree is a working local prototype. Testnet NetUID is assigned only after `register-subnet` succeeds. Do not treat local scores or localnet id `2` as the submission NetUID.

## What to run on a Mac

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python3 -m unittest discover -s tests -v
python3 -m sieve.sim
python3 scripts/local_http_demo.py
```

Chain reads on this Mac need `export SSL_CERT_FILE=/etc/ssl/cert.pem` when using the Python.org interpreter. Localnet notes: `docs/LOCALNET.md`. Incentive: `docs/INCENTIVE.md`. Pitch: `docs/PITCH.md`. Demo shot list: `docs/DEMO.md`.

HTTP miner / validator:

```bash
python3 neurons/miner.py --port 8091 --strategy honest
python3 neurons/validator.py --miner http://127.0.0.1:8091
```

`--network test` stays refused in the neuron scripts until a live testnet netuid is passed. Local HTTP demo does not need the chain.

## Layout

- `sieve/incentive.py` — scoring, copy penalty, EMA
- `sieve/miner_logic.py` — honest / lazy / poisoner / copier
- `neurons/miner.py`, `neurons/validator.py` — local processes
- `docs/INCENTIVE.md`, `docs/PITCH.md`, `docs/DEMO.md`

## Disclosure

New code for this hackathon. No code copied from other trees in the parent repository.

## License

MIT. See `LICENSE`.
