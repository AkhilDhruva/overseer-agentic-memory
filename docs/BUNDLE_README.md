# The Provenance Spine — paper bundle v3 (2026-07-02)

Self-contained, re-runnable snapshot of everything the paper depends on, frozen after the
Fable 5 fix + clean-verification run. Nothing here is asserted without a logged execution —
see `verification/FABLE5_EVIDENCE_LOG.md` for the full evidence log.

## Contents

| Path | What it is |
|---|---|
| `paper/main.tex`, `paper/references.bib`, `paper/main.bbl`, `paper/main.pdf` | The paper (source, bibliography, compiled bbl for arXiv, built PDF — 10 pp, builds clean) |
| `paper/Fable5_Verification_Run_Instructions.md` | The run instructions this bundle satisfies |
| `Fable5_Verification_REVIEW_and_Protocol.md` | Independent review that reconciled the instructions to the artifact |
| `tkg_spine_v2.py` | **Engine v2.1**, sha256 `2bd6c2a3858c07255c37f2007ceeed12190f1e1e3dd132bf50817f3a95161ed0` |
| `*.py` (13 files) | Complete v4 source tree — tree hash `cddc12ee…` recomputes inside this folder |
| `*.tsv` | All datasets incl. full-scale: `icews14_full.tsv` `f67d5d04…` (90,730 quads), `gdelt_full.tsv` `534e1443…` (3,419,604 quads). License: **CC BY-NC-SA 4.0 (non-commercial)** via BorealisAI/de-simple @ `b06c5b00` |
| `CANONICAL_SERIALIZATION_SPEC.md` | The hashed normal form (keystone for T4); §0 guards enforced in v2.1 |
| `tests/`, `verification/` | Property tests + the entire verification campaign: probes, ablations, Z3 (D2), baselines (D4), adversarial battery (D5), scaling (D6), fidelity (D7), full-scale logs (D1), Fable-5 extension battery (`fable5_extension.py`, 21/21), consolidated status, claims matrix, evidence log |
| `MANIFEST.sha256` | sha256 of every file in this bundle |

## Reproduce (from this folder)

```bash
# environment: Python 3.11.5, numpy 2.4.6 (scipy-openblas 0.3.31), scipy 1.17.1,
#              pytest, hypothesis, z3-solver
PYTHONHASHSEED=0 bash verification/reproduce.sh          # clean room, core suite, headline numbers
PYTHONHASHSEED=0 python verification/fable5_extension.py # 10^4 merge, excision, p95, clinical flagship
PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 python run_on_tkg.py icews14_full.tsv --k 8 --max-facts 200000
PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 python run_on_tkg.py gdelt_full.tsv  --k 8 --max-facts 80000
# interval corpora (the tested — and refuted — pre-registered prediction; see evidence log §2b):
PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 python run_on_tkg.py yago11k_interval.tsv     --k 8 --max-facts 200000
PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 python run_on_tkg.py wikidata12k_interval.tsv --k 8 --max-facts 200000
# regenerate the interval TSVs from the pinned ATiSE commit:
python verification/fetch_expand_yago_wikidata.py
```

Expected: 14/14 probes, 6/6 property tests, −B ablation 1 canonical vs order-sensitive shatter,
extension 21/21; ICEWS14-full rSVD 1.0036 / faithful==global 100.0% / hull-loss 55.3%;
GDELT-80k 1.0027 / 100.0% / 85.6%; YAGO11k 1.0000 / 100.0% / 66.3% (mean 1.028×);
Wikidata12k 1.0000 / 100.0% / 80.1% (mean 1.088×). rSVD-derived figures are backend-pinned;
structural/hash numbers are backend-independent. Note: the interval-corpus hull-loss result
**refutes** the paper's pre-registered prediction as stated — reported in the paper's Conclusion,
not smoothed.

## Integrity

Verify any file against `MANIFEST.sha256`; verify the source tree with
`sha256sum $(ls -1 *.py | sort) | sha256sum` → `cddc12eea99542d6d3fdd0b427df823d17fa9f5e55db5b717324ca3ddc96809a`.

Epistemic labels are load-bearing: T4 is **MEASURED (strong), not proven** (distinguishing half
conditional on SHA-256; Z3 log in `verification/D2_t4_proof.md`). Lineage ≠ truth.
