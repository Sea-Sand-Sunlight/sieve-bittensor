# Sieve · data-curation subnet · NetUID 792

[![ci](https://github.com/Sea-Sand-Sunlight/sieve-bittensor/actions/workflows/ci.yml/badge.svg)](https://github.com/Sea-Sand-Sunlight/sieve-bittensor/actions/workflows/ci.yml)

Sieve pays miners to keep one copy of each unique public record and to drop near-duplicates, junk, and poisoned rows.

Public training dumps repeat pages and can carry poisoned text. FineWeb, Dolma, and RedPajama all run dedicated dedup and quality filters before training ([Penedo et al., 2024](https://arxiv.org/abs/2406.17557); [Soldaini et al., 2024](https://arxiv.org/abs/2402.00159); [Weber et al., 2024](https://arxiv.org/abs/2411.12372)). Web-scale sets can also be poisoned after crawl ([Carlini et al., 2024](https://arxiv.org/abs/2302.10149)). Sieve turns that cleaning step into a Bittensor commodity: the validator builds a fresh labelled batch per miner, scores keep/drop answers, and sets weights.

```mermaid
flowchart LR
  V["Validator<br/>labels stay here"] -->|"64 records, fresh ids"| M["Miners"]
  M -->|"keep / drop + hash"| V
  V -->|"score = (F1_dup × F1_poison)²<br/>EMA α=0.3"| W["Weights on testnet 792"]
```

**Live testnet NetUID: `792`.** Localnet id `2` is not the submission id. Full metagraph: [`STATUS.md`](STATUS.md). Demo video: [https://youtu.be/-Ozf8Nq-8PM](https://youtu.be/-Ozf8Nq-8PM). Shot list: [`docs/DEMO.md`](docs/DEMO.md).

## Measured scores

Local simulation, 500 rounds, seed `sieve-sim-secret-v3`, 2026-12-29 UTC. Reproduce with `python3 -m sieve.sim --gate`; recorded output: [`docs/sim_summary.json`](docs/sim_summary.json). Not a testnet score.

| Miner | Mean |
|---|---|
| honest-a | 0.9152 |
| honest-b | 0.6170 |
| random | 0.0989 |
| copier | 0.0020 |
| keep-all, drop-all, poisoner | 0 |

Entity 0.9267 and memorizer v2 0.9995 are recorded and do not gate. honest-a stays the sample miner.

Testnet epochs 122–124 on 2027-01-01 UTC, after restarting on live hard-share 0.5 and `WEIGHT_POWER` 5. Each row is the first sample after that epoch's weights were revealed on both validators. Incentive is the raw u16 value.

| Epoch | Observed block | UID 0 weight (2 / 3) | UID 1 weight (2 / 3) | Incentive (2 / 3) |
|---|---|---|---|---|
| 122 | 8788864 | 0.804 / 0.196 | 0.729 / 0.271 | 38803 / 26731 |
| 123 | 8789225 | 0.880 / 0.120 | 0.888 / 0.112 | 52058 / 13476 |
| 124 | 8789584 | 0.805 / 0.195 | 0.793 / 0.207 | 57681 / 7853 |

UID 4–6 incentive and weights stayed 0 in all three epochs. Metagraph at block 8792195, 2027-01-02 UTC: [`STATUS.md`](STATUS.md) and [`docs/snapshot_8792195.json`](docs/snapshot_8792195.json). Details: [`docs/TESTNET.md`](docs/TESTNET.md). Incentive: [`docs/INCENTIVE.md`](docs/INCENTIVE.md). Pitch: [`docs/PITCH.md`](docs/PITCH.md).

## Quickstart

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python3 -m unittest discover -s tests -v
python3 -m sieve.sim --gate
python3 scripts/local_http_demo.py
```

On macOS, chain reads need `export SSL_CERT_FILE=/etc/ssl/cert.pem` when using the Python.org interpreter. Localnet notes: [`docs/LOCALNET.md`](docs/LOCALNET.md). Demo shot list: [`docs/DEMO.md`](docs/DEMO.md).

A hotkey is a validator when it has a validator permit, at least 100 total stake (`--min-validator-stake`), and `last_update > block_at_registration`, meaning it has set weights since registering. Miners and validators share this one rule. A new validator first burns its weight to UID 0 once and waits 120 seconds before querying miners. The standard Bittensor template instead drops any miner with a permit and more than `vpermit_tao_limit` ([default 4096](https://github.com/opentensor/bittensor-subnet-template/blob/539b77c30d60dea236ab1c48a3bde7f495caf516/template/utils/config.py#L229-L233)) stake, which would exclude staked miners.

HTTP miner / validator (local, no chain). Miners require `btauth/1` from a validator hotkey:

```bash
python3 neurons/miner.py --port 8091 --strategy honest
python3 neurons/validator.py --miner http://127.0.0.1:8091
```

## Run a miner

Third-party miners can register on testnet NetUID 792 and serve a public axon. Wallet files stay outside this repo. Do not paste a password, mnemonic, or seed. Each miner uses its own wallet. There is no mining swap and no token transfer from the subnet owner.

1. Create a wallet:

```bash
btcli wallet create --wallet YOUR_WALLET --wallet-hotkey YOUR_HOTKEY
```

2. Fund the coldkey with test TAO from the public faucet: [https://taoswap.org/testnet-faucet](https://taoswap.org/testnet-faucet).

3. Read the live registration burn, then register the hotkey. On 2027-01-01 UTC the burn was 0.0005 test TAO. Check again before you register. Proof-of-work registration is off on this subnet.

```bash
btcli subnet burn-cost 792 --network test
btcli subnet register --netuid 792 --network test --wallet YOUR_WALLET --wallet-hotkey YOUR_HOTKEY
```

`btcli subnet register` uses `--netuid`. `btcli subnet metagraph` and `btcli subnet burn-cost` take the netuid as a positional argument.

4. Serve a public axon. Use your public IPv4 and open that TCP port to the internet:

```bash
python3 neurons/miner.py --network test --netuid 792 --port 8091 --strategy honest \
  --wallet YOUR_WALLET --hotkey YOUR_HOTKEY \
  --serve-axon --external-ip YOUR_PUBLIC_IP --external-port 8091
```

`--serve-axon` advertises the endpoint on chain. `--external-ip` is the public IPv4 validators will query. Strategies: `honest`, `honest-ml`, `honest-b`, `lazy`, `copier`, `poisoner`. `honest-ml` needs the public BGE-small embedding model on CPU. Live testnet rounds mix share 0.5 from a validator-local pool with hidden labels. As of 2027-01-01 UTC, UID 2 and UID 3 advertise a public IPv4 axon. UID 4–6 still advertise a LAN address, so outside validators cannot query those three. A public axon is the path for an outside miner.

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
- `sieve/incentive.py` — duplicate F1, poison F1, EMA, `EMA^p` weights, burn on all-zero
- `sieve/miner_logic.py` — honest / honest-b / lazy / poisoner / copier
- `sieve/auth.py` — `btauth/1` sign and verify
- `neurons/miner.py`, `neurons/validator.py` — local and testnet processes
- `scripts/show_testnet.py` — public read of NetUID 792
- `scripts/check_claims.py` — checks every number in these docs against the snapshot and simulation data
- `STATUS.md`, `evidence/` — metagraph snapshot and sample round logs
- `docs/INCENTIVE.md`, `docs/PITCH.md`, `docs/DEMO.md`, `docs/TESTNET.md`
- `docs/MARKET.md`, `docs/SCALE.md`, `docs/ECONOMICS.md` — buyers, measured throughput, emission and costs
- `site/` — verify page built by `scripts/build_site.py`

## Disclosure

New code for this hackathon.

## License

MIT. See `LICENSE`.
