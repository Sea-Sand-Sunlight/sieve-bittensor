# Sieve — short pitch

Teams that train or evaluate models still drop duplicate and poisoned rows from public dumps by hand. FineWeb, Dolma, and RedPajama all run dedicated dedup and quality filters before training. Sieve turns that cleaning work into a Bittensor commodity: each round the validator builds a fresh labelled batch per miner; miners return keep/drop decisions; the validator scores duplicate F1 and poison F1 and sets weights.

Buyers: dataset curators, eval-set builders, and small labs that need a replayable keep-set rather than a private spreadsheet. A later paid API can export the signed keep-set. Emission bootstraps miners until that API exists.

Why a subnet: MinHash on one machine is cheap, but a buyer still needs a continuous, public check that the cleaner did the work. Sieve sits beside crawl subnets such as SN13 and search subnets such as SN22; it filters records, it does not collect them.

Local simulation (28/12/2026, 8 rounds): honest EMA ≈ 0.825; random ≈ 0.095; lazy, copier, and poisoner 0. Live testnet subnet: NetUID 792. Mainnet is out of scope for this hackathon.
