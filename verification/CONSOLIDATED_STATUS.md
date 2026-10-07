# TKG Spine — Consolidated Verification Status (hand-off to writing)

**Purpose.** This is the single source of truth for what the verification campaign established: every contribution claim with its epistemically-disciplined label, the cross-corpus empirical results with provenance, the data license boundary, and the honest limitations. It is the claim→evidence map the build brief (Appendix B) called for, now fully populated. The work now shifts from *verifying the construct* to *writing the paper that honestly describes what verification found.*

**Artifact under audit.** Engine `tkg_spine_v2.py` sha256 **`2bd6c2a3858c07255c37f2007ceeed12190f1e1e3dd132bf50817f3a95161ed0`** (v2.1, 332 lines, compiles, bitemporal; non-finite ingest guards enforced, open validity → JSON `null` in the version-anchor preimage). Tree versions: v1 `ae8adce0` (baseline) → v2 `3a8bfc50` (F2 bitemporal fix) → v3 `08161e36` (self-sim strip; engine byte-identical to v2, sha `40361e42…`) → **v4 `cddc12ee` (v2.1 engine, Fable 5 run 2026-07-02)**. **Every correctness line of the suite reproduced byte-identically on v2.1, and the full battery (incl. full-scale D1) was re-executed on it** — see `VERSIONS.md` v4 and `verification/_fable5_*.txt`.
**Env (pinned).** Python 3.11.5; numpy 2.4.6 / scipy-openblas 0.3.31.188.0; `PYTHONHASHSEED=0`; rSVD-derived numbers pinned with `OPENBLAS_NUM_THREADS=1`. Reproduce everything: `bash verification/reproduce.sh` (purges `.pyc`, compile-gates, runs the suite); acquire data: `bash verification/fetch_data.sh`.
**Labels.** `INHERITED` (cited prior art, primary-source-verified) · `MEASURED` / `MEASURED (strong)` (reproducible empirical/property evidence — NOT a proof) · `PROVEN` (machine-checked only) · `COROLLARY (argued)` (structural reduction) · `CONJECTURED` · `REFUTED`.

---

## 1. The bottom line — what the paper may honestly claim
- **Defensible novelty (the only two pillars):** (a) the **fusion** — decomposition-grounded signatures (Leg A) composed by a provably canonical join (Leg B) and content-addressed at every scale (Leg C) as one engine; and (b) the **B→C dependency (T4)** — canonical composition is **necessary** for a stable, de-duplicating summary address (shown by the −B ablation: 1 canonical CID vs 10,000 order-sensitive CIDs) and **sufficient by construction, modulo SHA-256 collision-resistance** (the distinguishing half; Z3 D2 check3 proves the assumption is load-bearing). T4 is **MEASURED (strong)**, not proven. *(2026-07-02: the earlier "necessary-and-sufficient" phrasing here and in main.tex was an overclaim — §4.2/−B supports necessity; the distinguishing direction is conditional on SHA-256. Fixed everywhere.)*
- **Conceded as inherited (do NOT claim as novel):** T1 order-invariance (CRDTs), T2 source-retention (provenance semirings / aggregation provenance), **T3 gap-preservation (D3: a corollary of aggregation provenance)**, and the bitemporal/append-only substrate (XTDB/Datomic/TerminusDB).
- **Scope guardrails:** systems/representation contribution, **not** a learning/link-prediction result (no MRR claimed); self-similarity is **removed**; "bitemporal" is now true (v2). Report hull-loss as a backend-pinned majority/range, never a bare %.

## 2. Claim → Evidence map (master)
| # | Claim | Label | Evidence (artifact) |
|---|---|---|---|
| T1 | Composition is order/bracketing/idempotence-invariant (one canonical address) | **INHERITED** (Shapiro CRDTs) **+ MEASURED (strong)** impl honors it | Phase1 P1 (5000 builds→1); `tests/` T1 (400 cases); −B ablation; Z3 D2 check1 (unsat) |
| T2 | Composed value retains its exact source set | **INHERITED** (Green 2007; Amsterdamer–Deutch–Tannen 2011) **+ MEASURED** | Phase1 P5 exact recovery (P=R=1.0); dedup tests |
| T3 | Gap-preservation (between-leaf): composed support keeps gaps; hull never the identity | **MEASURED** (property holds) | Phase1 P2/P4; `tests/` gap vs independent oracle (400); −gap ablation. Scope: operator only — per-leaf `[s,e)` is itself a hull (Leg A), so within-leaf gaps are NOT claimed |
| T3-novelty | Is gap-preservation independent of aggregation provenance? | **COROLLARY (argued) — NOT novel** | **D3** (`D3_t3_independence.md`): explicit reduction to K⊗M with `M=(interval-set unions, ∪)`; no structural obstruction → inherited |
| T4 | Canonical summary has a stable, distinguishing content address (B→C well-definedness) | **MEASURED (strong) — NOT PROVEN** | −B ablation (1 vs 2000 addresses; dedup True/False); Phase1 P1/P3; `CANONICAL_SERIALIZATION_SPEC.md` + oracle; **D2** Z3: sufficiency unsat (trivial), distinguishing conditional on SHA-256 (check3 sat proves the assumption is required), unbounded needs induction |
| T5a | Append-only valid-time auditability; `as_of` correct | **MEASURED** | Phase1 P4; bitemporal scenario |
| T5b | **Bitemporal**: independent valid- & transaction-time; late past-valid fact doesn't corrupt | **REFUTED (v1) → FIXED (v2) → MEASURED** | v1 single-axis (F2). v2 rewrite: Phase1 P4 now 4/4; `tx` excluded from anchor (same fact at tx=1 vs tx=3 → same anchor); full core re-passed |
| A1 | rSVD near-optimal rank-k | **MEASURED** | 1.0036 (ICEWS14-full), 1.0027 (GDELT), 1.0048 (slice) |
| A2 | Signatures reproducible (fixed seed) | **MEASURED** | Phase0 determinism (byte-identical CIDs) |
| A3 | Component↔relation purity modest (not semantic clustering) | **MEASURED** | 16.1% (ICEWS14-full), 31.4% (GDELT) |
| C1 | Tamper-evidence (change source → ancestors re-anchor; disjoint untouched) | **MEASURED (strong)** | Phase1 P3; D4 1000/1000; D5 |
| C2 | De-duplication (same knowledge → same address) | **MEASURED (strong)** | Phase1; −B; D4; D7.2 |
| B-struct | Faithful engine lossless (faithful == global optimum) | **MEASURED** (=100%, exact, full-scale) | B3 on all corpora incl. full ICEWS14 90k + GDELT 80k |
| B-metric | Hull-as-identity strictly worse on a **majority** of relation-groupings | **MEASURED — backend-pinned majority/range** | **55.3% (ICEWS14-full) / 58.9% (slice) / 61.1% (decade) / 85.6% (GDELT-80k)** (D1) — rSVD-derived ⇒ backend- & corpus-dependent |
| EFF | build O(1)/node; `as_of` O(log V) current / O(V) general bitemporal | **MEASURED (same-machine)** | D6 (build exponent ≈1.0, R²≥0.997); engine docstring |
| D7.1 | Confidence first-class, invalidatable, bitemporal | **MEASURED** | `D7_application_fidelity.md` |
| D7.2 | Multi-agent concurrent-write: identical discovery dedups; order-invariant merge; 0 reconciliation | **MEASURED** | D7.2 (8 writes→4 addresses; 3! orders→1) |
| D7.3 | Canonical compose+hash is not the once-per-hydrate bottleneck | **MEASURED (same-machine)** | 8.8µs/69µs/3.9ms @ 10/100/1000 leaves |
| SS | Self-similarity / fractal / box-counting | **REMOVED** (Directive 7, v3) | stripped from `run_on_tkg.py`, `fractal_experiment.py`, `fractal_backbone.py` |

## 3. Cross-corpus empirical results
| corpus | quads | unique facts | guarantees | rSVD | hull-loss (pinned) |
|---|---|---|---|---|---|
| ICEWS14 slice | 3,845 | 3,456 | all PASS | 1.0048 | 58.9% |
| ICEWS 2005–15 (decade) | 7,736 | 6,590 | all PASS | 1.0046 | 61.1% |
| **Full ICEWS14** | **90,730** | 50,295 (uncapped) | **all PASS at full scale** | 1.0036 | **55.3%** |
| **GDELT (80k cap)** | 1,877,600 (of 3.4M) | 80,000 (of 760,682) | **all PASS** | 1.0027 | **85.6%** |
| **YAGO11k (interval, yr-expanded)** | 437,727 | 20,214 | **all PASS** | **1.0000** | **66.3%** (mean 1.028×) |
| **Wikidata12k (interval, yr-expanded)** | 431,923 | 31,937 | **all PASS** | **1.0000** | **80.1%** (mean 1.088×) |
| synthetic | 500,000 | 8,000 | all PASS | 1.0009 | 49.4% |

**Prediction tested 2026-07-02 — REFUTED as stated:** the paper's pre-registered claim that interval corpora show *much lower* hull-loss FAILED (66–80% frequency, inside the event range). Corrected mechanism (in the paper): hull-loss *frequency* ← between-fact dispersion per relation grouping; *magnitude* ← within-fact recurrence (interval corpora: mean 1.028–1.088× vs 1.119–1.192× on event corpora; rSVD exact 1.0000 on block-interval matrices). Evidence: `FABLE5_EVIDENCE_LOG.md` §2b.

**Backend-independent (hard numbers, any platform):** canonicality, faithful==global=100%, exact recovery (P=R=1.0), tamper-evidence, dedup. **Backend-relative (pin or range):** rSVD ratio, hull-loss %. Honest hull-loss claim: *"strictly worse on a majority (~55–86%) of relation-groupings, backend-pinned, rising with the corpus's recurring-validity structure."*

## 4. Data provenance + license boundary
- **Source:** BorealisAI/de-simple @ commit `b06c5b00b41d29015507c44b5253fc43def3996d` (commit-pinned, immutable). Acquired 2026-06-29 via `verification/fetch_data.sh` (hash-verified). Underlying: ICEWS (Harvard Dataverse doi:10.7910/DVN/28075), GDELT (gdeltproject.org).
- **Hashes:** `icews14_full.tsv` `f67d5d04` (90,730); `gdelt_full.tsv` `534e1443` (3,419,604); per-split hashes in `D1_fullscale.md`.
- **License: CC BY-NC-SA 4.0 (NON-COMMERCIAL).** ✅ **Research/test use is permitted** with attribution. ShareAlike applies only if the dataset (not the results) is redistributed. **NC boundary:** fine for a research paper; a *commercial* product validated on this data would breach NC — switch to permissive data or license it then. Not legal advice.

## 5. Known limitations (state in the paper)
1. **Not a learning result.** No link-prediction/MRR claim; composes with TKGE models, doesn't compete.
2. **T4 is MEASURED (strong), not PROVEN.** Distinguishing rests on SHA-256 collision-resistance (stated assumption; D2 check3 proves it's required). A Lean/Coq proof of the non-crypto serialization-injectivity fragment is the upgrade path.
3. **T3/T1/T2 inherited.** Gap-preservation is a corollary of aggregation provenance (D3); order-invariance is CRDT theory; source-retention is provenance semirings.
4. **Dense Leg-A scale ceiling.** Full GDELT (760k unique facts ≈ 1.8 GB dense E×T matrix) exceeds practical memory; a sparse/streaming/tensor-train Leg-A is the fix. Structural guarantees are representation-independent and unaffected.
5. **Hull-loss % is backend-relative.** Report as a pinned majority/range; the structural `faithful==global=100%` is the hard number.
6. **`as_of` general bitemporal query is O(V).** Current-belief is O(log V); a global temporal index is unimplemented.
7. **Serialization edge case — CLOSED in v2.1 (2026-07-02):** non-finite floats forbidden in canonical input (spec §0) — ingest guards now enforced (`signatures_from_tensor`, `TemporalNode.append`); open validity (`valid_to=+inf`) encoded as JSON `null` in the version-anchor preimage, so every hashed preimage is strict RFC 8259. Remaining portability caveat: leaf-anchor float formatting is CPython-pinned (spec §5.1) — a cross-language CID claim still needs a fixed-precision decimal encoding.
8. **Compliance bound (from `audit_tests.py`):** the bare engine needs the external `AuditLedger` (hash-chain) + a sealed external timestamp for full delete/reorder/backdating tamper-evidence; per-version anchors alone don't commit history length.

## 6. Verification hygiene
- **Clean-room enforced:** `reproduce.sh` purges all `.pyc` + compile-gates + asserts `Version` has `tx` before any test — after the Jun-28 stale-`.pyc` incident (a "14/14" green had been certified against cached bytecode of the old engine; caught, fixed, re-verified clean). See `01_code_behavior_audit.md`.
- **Freeze-and-fork:** every result tagged to its engine/tree hash; fixes forked a new version.
- **Calibration:** four probe/test false-alarms were caught and corrected rather than reported as defects (P5 Concept-vs-leaf; n=1 label; D5 poisoning probe; D7 latency threshold) — false alarms held to the same bar as false passes.

## 7. Artifact index
`00_module_map` · `01_code_behavior_audit` · `02_math_verification` · `03_repro_log` · `05_ablations` · `CLAIMS_EVIDENCE_MATRIX` · `D2_t4_proof` · `D3_t3_independence` · `04_comparative_baselines` (D4) · `D5_adversarial_robustness_battery` · `06_performance_scaling` (D6) · `D1_fullscale` · `D7_application_fidelity` · `CANONICAL_SERIALIZATION_SPEC` · `equivalence_oracle` · `ENVIRONMENT` · `VERSIONS` · `FINAL_REVIEW` · `reproduce.sh` · `fetch_data.sh` · `tests/test_spine_properties.py`.
