# Sieve · data-curation subnet · NetUID 792

Sieve pays miners to keep one copy of each unique public record and to drop near-duplicates, junk, and poisoned rows.

Public training dumps repeat pages and can carry poisoned text. FineWeb, Dolma, and RedPajama all run dedicated dedup and quality filters before training ([Penedo et al., 2024](https://arxiv.org/abs/2406.17557); [Soldaini et al., 2024](https://arxiv.org/abs/2402.00159); [Weber et al., 2024](https://arxiv.org/abs/2411.12372)). Web-scale sets can also be poisoned after crawl ([Carlini et al., 2024](https://arxiv.org/abs/2302.10149)). Sieve turns that cleaning step into a Bittensor commodity: the validator builds a fresh labelled batch per miner, scores keep/drop answers, and sets weights.

```mermaid
flowchart LR
  V["Validator<br/>labels stay here"] -->|"64 records, fresh ids"| M["Miners"]
  M -->|"keep / drop + hash"| V
  V -->|"score = (F1_dup × F1_poison)²<br/>EMA α=0.3"| W["Weights on testnet 792"]
```

**Live testnet NetUID: `792`.** Localnet id `2` is not the submission id. Full metagraph: [`STATUS.md`](STATUS.md). Replacement demo video is built locally (`out/sieve_r5_792.mp4`, 3:38) and is not published yet. Shot list: [`docs/DEMO.md`](docs/DEMO.md).

## Measured scores

Local simulation, 500 rounds, seed `sieve-sim-secret-v3`, 29/12/2026. Archive: `out/sim/c62f037_20261229T035343Z/`. Not a testnet score.

| Miner | Mean |
|---|---|
| honest-a | 0.9152 |
| honest-b | 0.6170 |
| random | 0.0989 |
| copier | 0.0020 |
| keep-all, drop-all, poisoner | 0 |

Entity 0.9267 and memorizer v2 0.9995 are recorded and do not gate. honest-a stays the sample miner.

Live testnet, R2c epochs 55–57 on 29/12/2026 after the taskgen v3 restart. Incentive is the raw u16 value.

| Epoch | Block | UID 0 weight (2 / 3) | UID 1 weight (2 / 3) | Incentive (2 / 3) |
|---|---|---|---|---|
| 55 | 8764761 | 0.596 / 0.404 | 0.595 / 0.403 | 36307 / 29227 |
| 56 | 8765103 | 0.596 / 0.404 | 0.595 / 0.403 | 39037 / 26497 |
| 57 | 8765466 | 0.589 / 0.411 | 0.590 / 0.410 | 39382 / 26152 |

UID 4–6 stayed at 0. Snapshot metagraph at block 8765583: [`STATUS.md`](STATUS.md). Details: [`docs/TESTNET.md`](docs/TESTNET.md). Incentive: [`docs/INCENTIVE.md`](docs/INCENTIVE.md). Pitch: [`docs/PITCH.md`](docs/PITCH.md).

## What to run on a Mac

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python3 -m unittest discover -s tests -v
python3 -m sieve.sim --gate
python3 scripts/local_http_demo.py
```

Chain reads on this Mac need `export SSL_CERT_FILE=/etc/ssl/cert.pem` when using the Python.org interpreter. Localnet notes: [`docs/LOCALNET.md`](docs/LOCALNET.md). Demo shot list: [`docs/DEMO.md`](docs/DEMO.md).

A hotkey is a validator when it has a validator permit, at least 100 total stake (`--min-validator-stake`), and `last_update > block_at_registration`, meaning it has set weights since registering. Miners and validators share this one rule. A new validator first burns its weight to UID 0 once and waits 120 seconds before querying miners. The standard Bittensor template instead drops any miner with a permit and more than `vpermit_tao_limit` (4096) stake, which would exclude staked miners.

HTTP miner / validator (local, no chain). Miners require `btauth/1` from a validator hotkey:

```bash
python3 neurons/miner.py --port 8091 --strategy honest
python3 neurons/validator.py --miner http://127.0.0.1:8091
```

## Run a miner

Third-party miners can register on testnet NetUID 792 and serve a public axon. Wallet files stay outside this repo. Do not paste a password or mnemonic.

```bash
python3 neurons/miner.py --network test --netuid 792 --port 8091 --strategy honest \
  --wallet YOUR_WALLET --hotkey YOUR_HOTKEY \
  --serve-axon --external-ip YOUR_PUBLIC_IP --external-port 8091
```

`--serve-axon` advertises the endpoint on chain. `--external-ip` is the public IPv4 validators will query. Strategies: `honest`, `honest-b`, `lazy`, `copier`, `poisoner`. The current testnet miners advertise a LAN address, so outside validators cannot query them; a public axon is the path for an outside miner.

Testnet validator:

```bash
python3 neurons/validator.py --network test --netuid 792 --loop --wallet sieve-validator --hotkey default
```

Public read of the live subnet, no wallet:

```bash
python3 scripts/show_testnet.py
btcli subnet metagraph 792 --network test
```

The older form `btcli subnet metagraph --netuid 792 --network test` is rejected by `btcli` 11. `taostats.io` does not index Bittensor testnet.

## Layout

- `sieve/taskgen.py` — validator-side batch generator; labels never go on the wire
- `sieve/incentive.py` — duplicate F1, poison F1, EMA, burn on all-zero
- `sieve/miner_logic.py` — honest / honest-b / lazy / poisoner / copier
- `sieve/auth.py` — `btauth/1` sign and verify
- `neurons/miner.py`, `neurons/validator.py` — local and testnet processes
- `scripts/show_testnet.py` — public read of NetUID 792
- `scripts/build_video_r5.py` — replacement demo video (slides, VHS, TTS, SRT)
- `STATUS.md`, `evidence/` — metagraph snapshot and sample round logs
- `docs/INCENTIVE.md`, `docs/PITCH.md`, `docs/DEMO.md`, `docs/TESTNET.md`

## Disclosure

New code for this hackathon.

## License

MIT. See `LICENSE`.
