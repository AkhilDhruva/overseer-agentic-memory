# 03 — Reproducibility audit (artifact v1 `ae8adce0`, numpy 2.4.6)

Measured from clean seeded runs (`PYTHONHASHSEED=0`), then compared to `EXPECTED_NUMBERS.md`.

## Measured vs claimed
| Metric | Dataset | Claimed | Measured | Delta | Verdict |
|---|---|---|---|---|---|
| faithful == global optimum | ICEWS14 | 100% | **100%** | 0 | ✅ exact (structural) |
| faithful == global optimum | decade 7.7k | 100% | **100%** | 0 | ✅ exact |
| merge-order → 1 anchor | all | 1 | **1** | 0 | ✅ exact |
| exact source recovery | all | 1.0 | **1.0** | 0 | ✅ exact |
| rSVD vs optimal | ICEWS14 | 1.0055 | **1.0048** | -0.0007 | ✅ ~tolerance (numpy) |
| purity | ICEWS14 | ~17% | **17.7%** | +0.7 | ✅ reproduces |
| **hull-loss %** | ICEWS14 (3845 q) | **65.1%** | **58.9%** | **-6.2 pts** | ❌ outside tolerance |
| **hull-loss %** | decade (7736 q) | **74.9%** | **61.1%** | **-13.8 pts** | ❌ outside tolerance |
| mean / max hull-loss ratio | ICEWS14 | 1.23× / 3.37× | 1.19× / 3.60× | small | ⚠ shifts with above |

## Bisection of the hull-loss delta
- **Not a seed/order issue:** two consecutive runs are byte-identical on this metric (Phase 0 determinism gate). Within an environment it is fully deterministic.
- **Not (only) a data-cap issue:** matched the decade corpus to the claimed size (uncapped, quads=7736, relations=161 — matches the brief) and still measured 61.1% vs 74.9%.
- **Root cause = rSVD output is BLAS-backend-dependent.** The hull-loss statistic is computed over the `[S,E)` temporal supports that `signatures_from_tensor` derives from the randomized-SVD reconstruction (`run_on_tkg.py` builds `rel_ints` from `sigs`). The audit ran on **numpy 2.4.6 + scipy-openblas 0.3.31.188.0** (see `ENVIRONMENT.md`); a different numpy/BLAS (e.g. the author's unknown env, plausibly conda/MKL) yields a different (still near-optimal) factorization → different active-window intervals → different hull-loss %. **Confirmed NOT a threading effect**: `OPENBLAS_NUM_THREADS=1` reproduces 58.9% exactly. The author's interpreter had **no numpy at all** (VERSIONS.md), so the original stack is unrecoverable from this machine — it must be identified on the author's machine before any precise % is pinned into the paper (see ENVIRONMENT.md action items).

## Implication (feeds FINAL_REVIEW / B2)
The **structural** claim reproduces exactly and is the robust one: the faithful engine is lossless (faithful==global=100%), and a hull-as-identity store is strictly worse on a **majority** of relation-groupings (measured 59–63% across datasets/sizes; author reported 65–75%). The **specific percentage is not environment-portable** because it derives from rSVD. 
**Recommended paper edit:** report hull-loss as a qualitative majority with a range ("hull-as-identity is strictly worse on ~60% of relation-groupings on ICEWS14, rising with time-span"), OR pin numpy/BLAS and state it, OR recompute the metric on a deterministic interval source independent of rSVD. Do not print a single precise % as if portable.

## Files
`_run1.txt`, `_run2.txt` (determinism pair), `_run_big.txt` (capped), `_run_big_uncapped.txt` (7.7k). `make reproduce`: not yet scripted — the three `python run_on_tkg.py <file> [--max-facts N]` commands above regenerate everything (TODO: wrap in a script).
