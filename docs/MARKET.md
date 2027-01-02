# Market

Sieve sells a keep-set: one copy of each unique public record, with near-duplicates, junk, and poisoned rows dropped. The buyer already has a dump. The paid work is a continuous public check that the cleaner did the filtering.

## Intended buyers

- Teams that publish open datasets and already run a dedup pass before release.
- Fine-tune and eval teams that need a replayable keep-set with content hashes.
- Crawl and scrape subnets that collect records and then need a uniqueness filter. SN13 Data Universe scores stored data with a duplication factor: data held by many miners is worth less than data held by few ([Data Universe README](https://github.com/macrocosm-os/data-universe/)).

No customer, partner, or paid deployment is live. Testnet emission is the only live payment.

## Evidence that the cleaning step exists

Public training dumps repeat pages and can carry poisoned text.

- FineWeb deduplicates with MinHash and keeps one document per cluster ([Penedo et al., 2024](https://arxiv.org/abs/2406.17557)).
- Dolma filters web text with Gopher rules plus a C4 rule against paragraphs without ending punctuation ([Soldaini et al., 2024](https://arxiv.org/abs/2402.00159)).
- RedPajama-V2 attaches quality and dedup signals ([Weber et al., 2024](https://arxiv.org/abs/2411.12372)).
- Carlini et al. showed that 0.01% of LAION-400M could be poisoned for about $60 ([Carlini et al., 2024](https://arxiv.org/abs/2302.10149)).

Sieve does not collect records. It filters records those pipelines, or a lab dump, already hold.

## Price

Hypothesis only. No price is set. The planned model is usage-based pricing per million rows. CPU cost on the measured public miner host is in [`SCALE.md`](SCALE.md). That cost is not a price.

## After the contest

Plan, not a live result:

1. Keep the testnet subnet readable: public axons, snapshot, and the verify page.
2. Offer a replay API that returns each keep/drop decision with its content hash and the miner score.
3. Run a pilot with an outside dataset team. Mainnet is out of scope for this hackathon.
