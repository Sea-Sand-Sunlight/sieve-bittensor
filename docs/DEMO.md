# Sieve demo video

English narration with burned-in captions, about three and three-quarter minutes. Chain figures in this recording come from the 2027-01-02 UTC measurement at block 8792195. Current chain figures: [`snapshot_8792195.json`](snapshot_8792195.json). Simulation figures: [`sim_summary.json`](sim_summary.json). Hard-mode mix figures: [`limit_measures.json`](limit_measures.json). Narration rounds long numbers; slides show them in full. The replay and terminal shots also show the block and time recorded in the validator log. Axon addresses are omitted.

## Shots

1. Title: `Sieve · data-curation subnet · NetUID 792`.
2. Problem: FineWeb, Dolma, RedPajama, and data poisoning (Carlini et al.).
3. Commodity: keep one unique row; drop near-duplicates, junk, and poison. Live batches mix share 0.5 from a hidden-label pool.
4. Incentive, one round: 64 records per miner, labels stay on the validator, score = `(F1_dup × F1_poison)^2`.
5. Incentive, weights: EMA α=0.3, weights follow `EMA^5`, a separate batch per miner, signed requests.
6. Metagraph at block 8792195, 2027-01-02 UTC: seven UIDs and weights. UID 2 is honest-ml; UID 3 is honest. Incentive follows UID 0, which held 98.3% of validator stake.
7. Measured epochs 122–124: weights of both validators and incentive. Each pair is honest-ml / honest.
8. Replay of one scoring round from the testnet validator log in `evidence/uid0_rounds.jsonl`. The round score before EMA and the on-chain weight after EMA are separate columns.
9. Terminal on the Mac: five running neuron processes (two validators and miners UID 4–6) and recent validator log lines with block and UTC time. UID 2 and UID 3 run on a public host.
10. Adversarial table: 500-round v3 simulation. honest-a 0.9152, honest-b 0.6170. The generator-aware solver at 0.9995 is recorded and does not gate.
11. Limitations: public v3 task generator, live hidden-label mix, UID 2–3 public axons, UID 4–6 still on a LAN address, one coldkey for all miners, concentrated stake.
12. Why Bittensor: comparison with SN13 / SN22 / SN52.
13. Go-to-market: planned API delivery and planned usage-based pricing. No price is set and no paid customer is live. Mainnet is out of scope.
14. Repo, STATUS, and self-check: `show_testnet.py` and `btcli subnet metagraph 792 --network test`.
15. Close: Sieve on testnet NetUID 792.
