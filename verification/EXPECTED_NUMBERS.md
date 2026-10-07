# EXPECTED_NUMBERS — claimed targets from the source docs (sealed reference)

> **DECISION (2026-06-28): the old hull-loss figures 65.1% / 74.9% are DROPPED.** They were produced on an environment that no longer exists (the project interpreter had no numpy), so they are not reproducible and we do not cite them. Only figures reproducible on the pinned stack (numpy 2.4.6 / scipy-openblas 0.3.31, see `ENVIRONMENT.md`) are kept: hull-loss **58.9% (ICEWS14) / 61.1% (decade)**, reported as a qualitative majority. The table below is retained only as a historical record of what the source docs claimed — it is NOT a set of targets to hit.

> **Blind-protocol caveat (honest):** the plan asks that this file be sealed and not read back until after a blind measurement. In practice the auditor had already read the technical brief and run report *and* executed the pipeline during Phase 0 setup before this file was created, so perfect blindness was not achievable. Mitigation: both the claimed values (here) and the independently measured values (`03_measured.md`) are recorded verbatim with their source, and any delta is bisected to a cause rather than waved through as "within tolerance."

## Claimed (from `TKG_Technical_Brief.md` §5 and `tkg_run_report.md`)
| Metric | Dataset | Claimed |
|---|---|---|
| Hull-loss (relation-groupings where hull < faithful) | ICEWS14 (~3.8k) | **65.1%**, mean 1.23×, max 3.37× |
| Hull-loss | ICEWS 2005–15 (~7.7k) | **74.9%** |
| Hull-loss | synthetic 500k | **49.4%**, mean 1.167×, max 2.815× |
| faithful == global optimum | all | **100.0%** (must hold if engine is faithful) |
| rSVD vs optimal rank-k (Eckart–Young ratio) | ICEWS14 | **~1.0055** (0.55% above optimal) |
| rSVD ratio | synthetic 500k | **1.0009** |
| component↔relation purity (proxy) | ICEWS14 | **~17%** |
| Merge-order invariance | all | 10,000 builds → **1** anchor |
| Exact source recovery | all | **P = R = 1.0** |
| as_of point-in-time | — | hardware-relative (NOT a reproduce-to-tolerance target) |
| ingest throughput | — | hardware-relative |

## Notes on what is structural (must reproduce to tolerance) vs environment-sensitive
- **Structural / version-independent:** faithful==global=100%, merge-order→1 anchor, exact source recovery=1.0, tamper/dedup booleans. These MUST reproduce exactly.
- **rSVD-derived / numpy-version-sensitive:** rSVD-vs-optimal ratio, and the **hull-loss %** (it is computed from the `[S,E)` intervals that rSVD produces). A delta here is expected if numpy differs; it must be explained, not hidden.
