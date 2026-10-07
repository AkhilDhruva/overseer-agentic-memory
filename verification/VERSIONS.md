# Artifact version log

Reproduction results are tagged with the artifact hash they were measured against. Fork on every code fix.

## v1 — frozen baseline (audit start)
- **ARTIFACT_TREE_HASH (sha256 of `sha256sum` over sorted `*.py`):** `ae8adce0b19c5744d424e34847c6374505a4986289c26b53df839609a6e0d796`
- Per-file hashes: `verification/_srcfiles.sha256`
- No source files modified yet. This is the audit baseline.

## Environment
- OS: Windows 11; shell: Git Bash + PowerShell
- Python: 3.11.5 (C:\Python311, the only interpreter present)
- **numpy 2.4.6, scipy 1.17.1** — installed by the auditor (the project env had NO numpy; the author ran the pipeline in a different/unknown env). **BLAS/LAPACK = scipy-openblas 0.3.31.188.0** (OpenBLAS bundled in the numpy wheel), SIMD X86_V3, Intel Model 154. Full record + provenance caveat: **`verification/ENVIRONMENT.md`**; regenerate with `python verification/capture_env.py`. This is a **reproducibility caveat**: rSVD-derived numbers (rSVD-vs-optimal ratio, and the hull-loss % which flows from rSVD intervals) depend on this BLAS backend and may differ from the author's run (esp. if the author used a conda/MKL numpy). Thread count is NOT the variable — pinning `OPENBLAS_NUM_THREADS=1` gives identical figures here. Structural/integer/hash results (anchors, faithful==global, trace-back, dedup) are backend-independent.
- Test tooling: hypothesis 6.155.7, pytest 9.1.1
- Determinism knobs: `PYTHONHASHSEED=0`; seeds pinned inside scripts (`random.Random(...)`, `np.random.default_rng(...)`).

## v2 — F2 fix: bitemporal temporal layer
- **ARTIFACT_TREE_HASH:** `3a8bfc5089d04f8b6e6d5189bce8e824ab9563215e68d99cc8d78bd74e9c94e1`
- Per-file hashes: `verification/_srcfiles_v2.sha256`
- **Change:** `tkg_spine_v2.py` `Version`/`TemporalNode` rewritten from a single valid-time chain to a true **bitemporal** append-only log: independent **valid-time** (`valid_from`,`valid_to`) and **transaction-time** (`tx`, system-assigned & monotonic). `as_of(valid_t, tx_t=INF)`; backward-compatible `append(content, t)` / `as_of(t)`. **`tx` is EXCLUDED from the content anchor** (anchor = H over addr+content+valid interval) — verified: same `(content, valid interval)` learned at tx=1 vs tx=3 → identical anchor. A late, out-of-order, past-valid append no longer corrupts `as_of` (handled by the scan path).
- **Re-audit against v2 (all green):** root anchor unchanged `eb012aa979d9`; Phase 1 **14/14** (was 10/12 — the 4 bitemporal sub-checks now pass); −B ablation unchanged (1 vs 2000, dedup True/False); property tests 6/6; mutation non-vacuous; determinism PASS; `audit_tests.py` backward-compatible.
- **Complexity note (honest):** `as_of` current-belief is O(log V) on the in-order open-validity chain; the general bitemporal point query is O(V) scan (interval index = future work).

## v3 — self-similarity strip (Directive 7 cleanup)
- **ARTIFACT_TREE_HASH:** `08161e364ab0a424ae53dd686931de38ab070f4be16c3d8a5ae6c8c8bb54f6bd`
- Per-file hashes: `verification/_srcfiles_v3.sha256`
- **Change (NON-engine files only):** removed self-similarity / CR-contrast / box-counting code from `run_on_tkg.py` (block + `contrast`/`kmeans`/`canon`/`boxdim` helpers), `fractal_experiment.py` (Demos B & C + helpers; kept Demo A = Theorem 1/2 + Merkle), and `fractal_backbone.py` (unused `occ_jaccard` + the self-similarity docstring claim). Only removal-notes remain. `verify_backbone.py`, `fractal_experiment.py` (Demo A), and `run_on_tkg.py` all still run; root anchor unchanged `eb012aa979d9`.
- **Engine unchanged:** `tkg_spine_v2.py` hash = `40361e42b8dee2120561406dc16bbefa2a1772c655e606b7b3b440c266c2f0bf` — IDENTICAL to v2. Therefore all engine-level results (Phase 1/2/5, −B ablation, and the **D4/D5/D6** Part II audits run by workflow `wxp4n1137`) are validly attributed to engine `40361e42` ≡ tree v2 `3a8bfc50` ≡ tree v3 `08161e36`.

## v4 — v2.1 engine: canonical-spec §0 ingest guards + portable open-validity encoding (Fable 5 run, 2026-07-02)
- **Engine hash:** `tkg_spine_v2.py` = `2bd6c2a3858c07255c37f2007ceeed12190f1e1e3dd132bf50817f3a95161ed0` (332 lines; compiles; bitemporal).
- **ARTIFACT_TREE_HASH:** `cddc12eea99542d6d3fdd0b427df823d17fa9f5e55db5b717324ca3ddc96809a`
- **Change (engine, two guards + one encoding):**
  1. `signatures_from_tensor` rejects non-finite input tensors (ValueError) — closes the spec §0 "specified, not enforced" gap.
  2. `TemporalNode.append` rejects NaN anywhere and non-finite `valid_from`; `valid_to` may be finite or `+inf` (open validity — the engine's own sentinel, used by the O(log V) fast path); `-inf`/NaN rejected.
  3. Open validity is now encoded as JSON `null` in the **version-anchor preimage** (was the bare token `Infinity`, which is invalid RFC 8259 and non-portable). Every hashed preimage is now strict JSON. Concept and leaf anchors are byte-identical to v2/v3 (their preimages never contained non-finite floats); only open-validity **version** anchors change, and no recorded result pins an absolute version-anchor value (verified by grep before the change).
  4. `canonical_bytes` / `H` themselves are UNCHANGED (the D5 fuzz contract hashes raw non-finite floats deterministically and still passes).
- **Re-verification on v4 (all green, 2026-07-02):** reproduce.sh determinism PASS; Phase 1 14/14; property tests 6/6; mutation non-vacuous; −B/−gap ablations PASS; headline numbers byte-identical (rSVD 1.0048, faithful==global=100.0%, hull-loss 58.9% slice); D5 6/6; D4 all dims; D7 all; D2 Z3 verdicts unchanged; audit_tests unchanged; full-scale D1 re-run on v4; NEW extension battery `fable5_extension.py` 21/21 (merge-order 10^4, first-run poisoned-lineage excision, p95, clinical flagship). Log: `verification/_fable5_*.txt`.
