# Sieve · data-curation subnet · NetUID 792

Public training dumps repeat pages and can carry poisoned text. FineWeb deduplicates with MinHash and keeps one document per cluster ([Penedo et al., 2024](https://arxiv.org/abs/2406.17557)). Dolma filters Common Crawl with CCNet, Gopher, and C4 rules ([Soldaini et al., 2024](https://arxiv.org/abs/2402.00159)). RedPajama-V2 attaches quality and dedup signals so a later pipeline can drop rows ([Weber et al., 2024](https://arxiv.org/abs/2411.12372)). Carlini et al. showed that web-scale sets can be poisoned after crawl, including 0.01% of LAION-400M for about $60 ([Carlini et al., 2024](https://arxiv.org/abs/2302.10149)).

Sieve turns that cleaning step into a Bittensor commodity. Each round the validator builds a fresh labelled batch of 64 records per miner. Miners return keep or drop. The validator scores duplicate F1 and poison F1, sets weights, and keeps the labels.

Buyers are dataset curators, eval-set builders, and small labs that need a replayable keep-set. No paid customer is live. No Sieve price per million rows is published or measured. Testnet emission is the only live payment.

Why a subnet: MinHash on one machine is cheap, but a buyer still needs a continuous public check that the cleaner did the work. SN13 Data Universe scrapes social data. SN22 Desearch crawls and indexes pages. SN52 Dojo is a generative-model contest. Sieve does not collect records. It filters records those crawl subnets, or a lab dump, already hold.

Local simulation, 500 rounds, 29/12/2026: honest-a 0.9152; honest-b 0.6170; random 0.0989; keep-all, drop-all, and poisoner 0. Live testnet NetUID 792, R2c epoch 57: incentive 39382 / 26152 for honest-a / honest-b; lazy, copier, and poisoner 0. The owner validator holds 90.2% of validator stake, so incentive follows its weights. Full table: `STATUS.md`.

Roadmap: keep testnet 792 live; publish a public miner axon path; later draw rounds from real corpora with hidden labels. Mainnet is out of scope for this hackathon. Scale on testnet today is seven neurons on one machine, which shows the incentive, not decentralization.
