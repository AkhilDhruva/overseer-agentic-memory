# Numerical environment — what the verification tests ran on

> Why this file exists: every number downstream of the randomized SVD is sensitive to the **BLAS/LAPACK backend**, not just the numpy version. Reproducing an rSVD-derived figure (e.g. hull-loss %) requires pinning *this whole stack*. The structural/integer/hash facts (anchors, faithful==global, exact recovery) are backend-independent.

## Exact stack the audit used (artifact v1 `ae8adce0`, measured 2026-06-28)
| Layer | Value |
|---|---|
| Python | 3.11.5 (MSC v.1936, 64-bit AMD64) — `C:\Python311\python.exe` |
| OS | Windows 10/11 build 10.0.26200 |
| CPU | Intel64 Family 6 **Model 154** (Alder Lake mobile), AMD64 |
| **numpy** | **2.4.6** (`C:\Python311\Lib\site-packages\numpy`) |
| scipy | 1.17.1 |
| **BLAS** | **scipy-openblas 0.3.31.188.0** (OpenBLAS bundled in the numpy wheel; detected via pkgconfig) |
| **LAPACK** | **scipy-openblas 0.3.31.188.0** (same OpenBLAS) |
| numpy SIMD | X86_V3 (AVX2-class) |
| compilers (wheel) | MSVC 19.44, Cython 3.2.4 |
| BLAS threading | `OMP_NUM_THREADS` / `OPENBLAS_NUM_THREADS` / `MKL_NUM_THREADS` / `NUMEXPR_NUM_THREADS` = **unset** (OpenBLAS default = all cores) |
| `PYTHONHASHSEED` | **0** (pinned for all runs) |

Reproduce this capture: `python verification/capture_env.py` (writes the table above).

## Provenance caveat (critical for F1)
The project's only interpreter (`C:\Python311`) had **no numpy installed** when the audit began — the author ran the pipeline in a **different, now-unknown environment**. So the auditor installed numpy 2.4.6 fresh. **The original numpy/BLAS that produced the cited 65.1% / 74.9% hull-loss figures is not recoverable from this machine.** Until that original stack is identified, we cannot say whether 65% (author env) or 59% (this env) is "the" number — only that both are internally deterministic and the *qualitative* claim (hull strictly worse on a majority of relation-groupings) holds in both.

## Action items before editing any rSVD-derived figure into the paper
1. **Find the author's original env.** Check the machine/venv/conda where the 65% run happened: `python -c "import numpy; numpy.show_config()"` there. Look specifically for **MKL vs OpenBLAS** and the numpy version — a conda numpy typically links MKL and will give different rSVD output than this OpenBLAS wheel.
2. **Reproduce 65% on that env** (run `run_on_tkg.py icews14_real.tsv` there). If it reproduces, 65% is the author-env figure and 59% is the OpenBLAS figure — both real, neither wrong.
3. **Then pin and report.** Either (a) state the exact stack (this file) beside the figure, or (b) report hull-loss as a qualitative majority/range. Do not print a bare precise % without the stack pinned.
4. **Belt-and-suspenders for bit-reproducibility:** set `OPENBLAS_NUM_THREADS=1` (and `OMP_NUM_THREADS=1`) to remove any BLAS-threading reduction-order nondeterminism. (The Phase-0 determinism gate was already byte-identical run-to-run *without* this, but pinning threads guarantees it across machines with different core counts.)

## Generalize (the F1 lesson)
Treat **every** rSVD-derived statistic as backend-sensitive: rSVD-vs-optimal ratio (1.0048 here), the derived `[S,E)` intervals, and anything computed from them (hull-loss). Pin the stack or report a range. The exact-integer/hash guarantees (T1 canonicality, T4 address stability, tamper-evidence, exact recovery, faithful==global=100%) are **not** backend-sensitive and can be stated as hard facts.

## Paste-ready block for the paper's Reproducibility Appendix
> **Which numbers are reproducible-anywhere vs environment-relative.** This work separates two classes of result:
> - **Backend-independent (exact, reproducible on any platform):** all identity/structural guarantees — canonical-form/CID stability under reordering (T1), summary-address stability and dedup (T4), tamper-evidence, exact source recovery (P=R=1.0), and `faithful == global optimum = 100%`. These are integer/set/SHA-256 facts; they do not depend on the linear-algebra backend. Cite them as hard numbers.
> - **Backend-relative (pin or report as a range):** every statistic computed from the randomized-SVD output — the rSVD-vs-optimal ratio (≈1.005), the derived `[S,E)` temporal supports, and the hull-loss percentage. These vary with the numpy/BLAS build because randomized SVD yields different (still near-optimal) factors on different LAPACK. We therefore report hull-loss as a **qualitative majority** ("a hull-as-identity store is strictly worse on a majority of relation-groupings — ~59–61% measured on ICEWS14 / the 2005–15 corpus, rising with time-span") and pin the stack: **numpy 2.4.6, scipy-openblas 0.3.31.188.0, Python 3.11.5, `PYTHONHASHSEED=0`** (full detail above). A reviewer who reruns on a different BLAS (e.g. MKL) and gets a nearby percentage *confirms* the majority claim rather than contradicting a brittle point estimate.

## Pinned lock
Full freeze: `verification/requirements.lock`. Minimal numerical pin for reproduction:
```
numpy==2.4.6        # bundles scipy-openblas 0.3.31.188.0
scipy==1.17.1
# for an MKL comparison run instead: install numpy from conda-forge (links MKL) and re-measure
```
