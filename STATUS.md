# STATUS

Draft after R2b3. The metagraph table, extrinsic ids, and chain weights wait for R2c.

## Limitations of this testnet deployment

- All 7 neurons (2 validators, 5 miners) run on one machine operated by the subnet owner; the 5 miner hotkeys share one coldkey. This demonstrates incentive mechanics, not decentralization.
- Miner axons advertise a private LAN address, so outside validators cannot query them. Third-party miners can register and serve their own public axon (see README, "Run a miner").
- The owner validator holds most of the active validator stake, so Yuma consensus follows its weights. UID1 runs the same open-source code independently (own secret, own EMA). Stake share and per-round agreement are filled from the R2c measurement.
- A validator with stake can still relay a challenge to another miner. The 100 alpha floor and the loss of the miner role after a weight commit are the only brakes.
- The task generator is public, and its labels are a deterministic function of record text. A generator-aware solver that reads `sieve/taskgen.py` scores 0.9995 (500 rounds); the constant-free reference miner scores 0.9152; an entity-aware variant without generator constants scores 0.9267. Any public synthetic generator admits such a spec-optimal solver. Trivial and cheating strategies (keep-all, drop-all, random, copier, poisoner) stay at or below 0.0989. Roadmap: rounds drawn from real corpora with hidden labels, model-generated paraphrases, rotating transformation families, a human-audited sample set.
- Testnet only. taostats does not index testnet; verify with `btcli subnet metagraph --netuid 792 --network test`.
