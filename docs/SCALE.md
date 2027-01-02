# Scale

Measured 2027-01-02 UTC on taskgen v3 batches of 64 records, hard-share 0. Twenty batches, 1,280 rows. Raw values: [`scale_measures.json`](scale_measures.json). Live mixed rounds are slower on `honest-ml` because embeddings run on kept rows; these figures are the v3 path.

## Miner throughput

| Host | Strategy | Rows / second | Seconds for 1,280 rows |
|---|---|---:|---:|
| Mac, Apple M1 Pro, 10 cores, 32 GB | honest-a | 2587.252 | 0.495 |
| Mac, Apple M1 Pro, 10 cores, 32 GB | honest-ml | 272.179 | 4.703 |
| Public VPS, 2 vCPU, 3910 MiB | honest-a | 536.795 | 2.385 |
| Public VPS, 2 vCPU, 3910 MiB | honest-ml | 47.804 | 26.776 |

The VPS measurement ran while the two public miners stayed up. Mean v3 scores on that seed: honest-a 0.9168, honest-ml 0.9681. Those scores are not the 500-round simulation gate.

## Validator round time

Local scoring of honest-a on one 64-record batch, Mac, sequential:

| Miners scored | Seconds |
|---:|---:|
| 1 | 0.024 |
| 2 | 0.049 |
| 3 | 0.073 |
| 4 | 0.093 |
| 5 | 0.116 |

Live testnet, five miners, 199 intervals from 2027-01-01T23:04:58Z to 2027-01-02T01:04:38Z: UID 0 median 34.931 s, mean 36.080 s; UID 1 median 34.942 s, mean 36.080 s. The live round is dominated by the 12 second query timeout and chain reads, not by local honest-a scoring.

## Projection

Projection, not a measurement. If one validator scores `m` miners one after another and each query waits up to 12 seconds, an upper bound is `m × 12` seconds plus chain time. At the live median of about 35 seconds for five miners, one validator completes about 103 rounds per hour.

## CPU cost per million rows

Projection from the VPS rows/second and the listed Regular Cloud Compute price of $20 per month for 2 vCPU / 4 GB ([Vultr pricing](https://www.vultr.com/pricing/compute/), read 2027-01-02). Formula: `(1,000,000 / rows_per_second) / (30 × 24 × 3600) × 20`.

| Strategy | VPS rows / second | USD per million rows |
|---|---:|---:|
| honest-a | 536.795 | 0.0144 |
| honest-ml | 47.804 | 0.1614 |

This is machine time on that host. It is not a sale price.
