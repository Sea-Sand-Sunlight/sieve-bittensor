# Sieve demo video script

Do **not** upload `out/sieve_demo_792.mp4`. That take leaks a local username and filesystem path, has no audio, and is not the submission video.

Replacement video, built 29/12/2026 from slides and VHS terminal captures. English TTS (`say -v Samantha`) and burned-in SRT. Length 3:38. File: `out/sieve_r5_792.mp4`. Sidecar captions: `out/sieve_r5_792.srt`. Not published. Owner uploads YouTube unlisted (OD-B5b). Agent does not submit.

Rebuild:

```bash
python3 scripts/build_video_r5.py
```

Needs `vhs`, `ffmpeg` with libass, Pillow, and macOS `say`. Terminal prompt is `sieve $`. Font size 26. Metagraph printer omits axon records.

## Shots

1. Title 8s: `Sieve · data-curation subnet · NetUID 792`.
2. Problem and buyer 20s: FineWeb, Dolma, RedPajama, Carlini. No paid customer is live.
3. Commodity 15s: keep one unique row; drop near-duplicates, junk, and poison.
4. Incentive 35s: 64 records per miner, labels stay on the validator, score = `(F1_dup × F1_poison)²`, EMA α=0.3.
5. Metagraph 30s: live public read, seven UIDs, weights, axon column omitted. Incentive follows UID 0 at 90.2% of validator stake.
6. Live round 25s: `evidence/uid0_rounds.jsonl`, scores for UID 2–6.
7. Adversarial table 20s: 500-round sim. honest-a 0.9152, honest-b 0.6170. Generator-aware solver 0.9995 is recorded and does not gate.
8. Why Bittensor, market, GTM 35s: SN13 / SN22 / SN52. No published Sieve price. Mainnet out of scope.
9. Repo, STATUS, self-check 20s: `show_testnet.py` and `btcli subnet metagraph 792 --network test`. taostats does not index testnet.
10. Close 10s: Track 1 uses live testnet NetUID 792, not localnet id 2.

## Voice-over (English)

Sieve. Data-curation subnet. Testnet NetUID 792.

Public training dumps repeat pages and can carry poisoned text. FineWeb, Dolma, and RedPajama run dedup and quality filters. Buyers are curators, eval-set builders, and small labs. No paid customer is live.

The commodity is unique, non-poisoned public records. Miners keep one unique row. They drop near-duplicates, junk, and poison.

Each round the validator builds 64 records per miner. Labels stay on the validator. Miners return keep or drop plus a content hash. The score is F1 duplicate times F1 poison, then squared. That AND gate zeros keep-all and drop-all. Scores enter an EMA with alpha 0.3. A zero score multiplies that EMA by 0.7.

Live testnet 792 has seven UIDs: two validators and five miners. Incentive follows owner validator UID 0. UID 0 holds 90.2 percent of validator stake. UID 1 runs the same open-source code with its own secret and EMA. Honest-a incentive is above honest-b. Lazy, copier, and poisoner stay at zero.

This is one live scoring round from the owner validator. Honest-a scores above honest-b. Lazy and poisoner score zero. Copier fails with unknown id, because record ids change every round.

On 500 simulation rounds, honest-a averages 0.9152 and honest-b 0.6170. Random stays at 0.0989. Keep-all, drop-all, and poisoner score zero. A generator-aware solver is recorded at 0.9995 and does not gate.

MinHash on one machine is cheap. A buyer still needs a public check of the cleaning work. SN13 scrapes social data. SN22 crawls and indexes pages. SN52 is a generative-model contest. Sieve does not collect records. It filters records those dumps already hold. No Sieve price per million rows is published. Mainnet is out of scope for this hackathon.

The public repo is Sea-Sand-Sunlight sieve-bittensor. STATUS lists the metagraph and extrinsics. Self-check with show testnet or btcli on testnet. taostats does not index testnet.

Sieve. Data-curation subnet. Testnet NetUID 792. Track 1 uses live testnet, not localnet id 2.
