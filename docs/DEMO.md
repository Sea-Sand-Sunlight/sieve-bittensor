# Sieve demo video

English narration with burned-in captions, about three and a half minutes. Chain figures in this recording come from the 2026-12-29 UTC measurement at block 8765583. Current chain figures: [`snapshot_8792195.json`](snapshot_8792195.json). Simulation figures: [`sim_summary.json`](sim_summary.json). Narration rounds long numbers; slides show them in full. The replay and terminal shots also show the block and time recorded in the validator log. Axon addresses are omitted.

## Shots

1. Title: `Sieve · data-curation subnet · NetUID 792`.
2. Problem: FineWeb, Dolma, RedPajama, and data poisoning (Carlini et al.).
3. Commodity: keep one unique row; drop near-duplicates, junk, and poison.
4. Incentive, one round: 64 records per miner, labels stay on the validator, score = `(F1_dup × F1_poison)^2`.
5. Incentive, weights: EMA α=0.3, a separate batch per miner, signed requests.
6. Metagraph at block 8765583, 2026-12-29 UTC: seven UIDs and weights. Incentive follows UID 0, which held 97.4% of validator stake.
7. Measured epochs 55–57: weights of both validators and incentive.
8. Replay of one scoring round from the testnet validator log in `evidence/uid0_rounds.jsonl`. The round score before EMA and the on-chain weight after EMA are separate columns.
9. Terminal on the host: the seven running neuron processes and recent validator log lines with block and UTC time.
10. Adversarial table: 500-round simulation. honest-a 0.9152, honest-b 0.6170. The generator-aware solver at 0.9995 is recorded and does not gate.
11. Limitations: public task generator, LAN axons, one coldkey for all miners, concentrated stake.
12. Why Bittensor: comparison with SN13 / SN22 / SN52.
13. Go-to-market: planned API delivery and planned usage-based pricing. No price is set and no paid customer is live. Mainnet is out of scope.
14. Repo, STATUS, and self-check: `show_testnet.py` and `btcli subnet metagraph 792 --network test`.
15. Close: Sieve on testnet NetUID 792.
