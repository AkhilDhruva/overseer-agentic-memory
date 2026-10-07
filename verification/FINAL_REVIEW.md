# FINAL REVIEW — TKG Substrate rigor verification

**Artifact:** v1 `ae8adce0` (baseline) → v2 `3a8bfc50` (F2 fix) → v3 `08161e36` (self-sim strip). Engine `tkg_spine_v2.py` sha256 `40361e42` (313 lines, compiles, bitemporal). **Env:** Python 3.11.5, numpy 2.4.6 (auditor-installed; the project interpreter had none). **Method:** verification-by-execution — every status below is backed by a committed script whose run is in `verification/`.

> **PROCESS FAILURE FOUND & FIXED (2026-06-28).** An earlier "v2 green / 14/14" certification was produced with stale `__pycache__/*.pyc` present (incl. a Jun-26 cpython-310 build of the OLD uni-temporal engine). Stale bytecode can make a script import a different engine than the source — symptoms: no `tx` field, `append()` crash. This violated Phase 0's clean-run gate / Directive 2 (a result is verified only if a clean run could have falsified it). **Fix:** `reproduce.sh` now (a) purges all `.pyc`, (b) gates on `py_compile tkg_spine_v2.py`, (c) asserts `Version` has `tx` — before any test. **Re-verified clean-room:** the engine compiles, is bitemporal, and `phase1` is a genuine **14/14** post-purge; determinism PASS; −B 1-vs-2000. The truncation/`SyntaxError` reported in one audit did NOT reproduce on the on-disk file (313 lines, AddressRegistry intact, sha256 `40361e42`) — if a working copy shows it, that copy is divergent and should be restored from this hash.

**Headline:** the **Leg A/B/C core is sound and behaves as the paper says** — canonical composition, gap-preservation, content-addressing, tamper-evidence, and exact source recovery all pass under adversarial execution, and the central **B→C dependency (T4) is demonstrated decisively** by the −B ablation. Of the two issues found in v1: **F2 (bitemporal) is now FIXED in v2** (`3a8bfc50`) — the engine is genuinely bitemporal and the full core re-passed; **F1 (hull-loss not portable)** is resolved by keeping only the reproducible figures on a pinned numerical stack and reporting them as a qualitative majority. Neither touched the core contribution.

---

## (a) RESOLVED / AT-RISK
1. **F2 (bitemporal) — RESOLVED in v2 (`3a8bfc50`).** `TemporalNode`/`Version` rewritten as a true bitemporal append-only log: independent valid-time and transaction-time (`tx`, monotonic). A late, out-of-order, past-valid append no longer corrupts `as_of`; `as_of(valid_t, tx_t)` answers "what we knew AND when." `tx` is **excluded from the content anchor** (verified: same fact at tx=1 vs tx=3 → identical anchor), so dedup/B→C are preserved. Phase 1 went 10/12 → **14/14**; full core re-passed (root anchor unchanged, −B unchanged, property/mutation/determinism green, `audit_tests.py` backward-compatible). The paper's "bitemporal" / "what it knew *and when*" claim is now TRUE. *One honest refinement:* `as_of` is O(log V) for current-belief, O(V) for the general bitemporal query — state that.
2. **F1 (hull-loss not portable) — resolved by keeping only reproducible numbers.** The unrecoverable 65.1% / 74.9% (different, now-gone environment) are **dropped**. Reproducible figures on the pinned stack (numpy 2.4.6 / scipy-openblas 0.3.31, `ENVIRONMENT.md`): **58.9% (ICEWS14) / 61.1% (decade)**. The metric derives from rSVD `[S,E)` intervals, so it is backend-relative. **→ Report as a qualitative majority ("hull strictly worse on a majority — ~59–61% measured — of relation-groupings, rising with time-span"), with the backend stated.** The structural `faithful == global == 100%` reproduces exactly and carries the hard-number weight.
3. **T4 must not be labeled "proven"; T3-novelty must not be asserted.** No mechanical proof produced. **→ T4 = MEASURED (strong); T3 formal independence = CONJECTURED/open.** (See D2/D3.)
4. **Self-similarity code still present** (`run_on_tkg.py` ~202–221, `fractal_experiment.py`) though out of scope (Directive 7). **→ Strip it.**

## (b) CONFIRMED — labeled (the load-bearing core holds)
- **T4 / B→C dependency — MEASURED (strong), decisive.** Same 12-leaf concept in 2000 ingestion orders → **1** canonical address vs **2000** with an order-sensitive merge; dedup works canonically, breaks without (`phase5_ablations.py`). The stop-and-flag "−B does not destabilize" condition did **not** trigger — the dependency is real.
- **Canonical composition (T1) — INHERITED + MEASURED (strong).** 5000 random orders×bracketings → 1 anchor; 400 Hypothesis cases; hash is provably over the sorted leaf set.
- **Gap-preservation (T3 property) — MEASURED.** `occupancy()` matches an independent point-set oracle over 400 cases; the lossy hull is correctly quarantined to a derived view, never the identity.
- **Content-addressing / tamper / dedup / exact recovery (Leg C) — MEASURED (strong).** Change a leaf → anchor changes; reorder → same; trace = exact leaf set (P=R=1.0).
- **Leg A numerics — MEASURED.** rSVD 0.46–0.48% above optimal; signatures deterministic; purity ~17% (honestly modest).
- **Determinism — PASS.** Two runs byte-identical on all correctness numbers (timing exempt).
- **Tests are non-vacuous** — two injected mutants (constant hash; order-sensitive identity) are both caught.

## (c) Reproducibility deltas (vs `EXPECTED_NUMBERS.md`, artifact v1)
| Metric | Claimed | Measured | Verdict |
|---|---|---|---|
| faithful==global, merge-order→1, exact recovery | 100% / 1 / 1.0 | identical | ✅ exact |
| rSVD vs optimal | ~1.0055 | 1.0046–1.0048 | ✅ ~tolerance |
| purity | ~17% | 16.6–17.7% | ✅ |
| hull-loss % (ICEWS14 / decade) | (old env, dropped) | **58.9 / 61.1** (pinned stack) | report as majority/range; backend-relative |
| throughput / latency | (various) | same-machine-relative only | exempt (B2) |

## (d) Part II status + what to push next
- ~~Fix F2 (bitemporal)~~ — **DONE (v2 `3a8bfc50`).**
- **D2 — DONE.** Z3 mechanical check (`D2_t4_proof.md`): T4 stays **MEASURED (strong), NOT PROVEN** — the faithfulness gate held. Sufficiency (order/bracketing/idempotence) is unsat-on-negation but near-trivial; distinguishing is conditional on SHA-256 collision-resistance (Z3 *proved the assumption is required*); unbounded injectivity needs induction. Upgrade path: a Lean/Coq proof of the non-crypto serialization-injectivity fragment.
- **D4 — DONE** (`04_comparative_baselines.md`): engine measured on all fair dimensions (exact recovery 2000/2000, merge-order 5000→1, gap 500/500, tamper 1000/1000, bitemporal as_of correct, verify latency ~linear in leaves); comparison vs TerminusDB/Datomic/XTDB/IPLD/Zep by documented behavior, with honest non-leads (Datomic/XTDB match bitemporal; TerminusDB/IPLD cover byte-tamper — Spine's axis is tamper-evidence over *meaning*).
- **D5 — DONE** (`D5_adversarial_robustness_battery.md`): **6/6** — reordering (1700→1 anchor), poisoning (traceable+removable), replay (idempotent), schema drift (no re-index), fuzzing (21 cases, 0 crashes incl. unicode/NUL/50k-set/±inf), collision/forgery (0 in 20000; reduces to SHA-256). Caught+corrected one probe false-alarm. Spec note: NaN serializes to `NaN` (non-strict JSON) — deterministic, flag for spec.
- **D6 — DONE** (`06_performance_scaling.md`): build linear (exponent ≈1.0, R²≥0.997 = O(1)/node); current-belief `as_of` O(log V); new general bitemporal `as_of` is O(V) scan (measured). Hardware-relative.
- **D3 — DONE** (`D3_t3_independence.md`): **REDUCES → COROLLARY (argued).** An earnest reduction of between-leaf gap-preservation to the K⊗M aggregation-provenance construction goes through cleanly — it is aggregation in the commutative-idempotent monoid `M = (interval-set unions, ∪)`; choosing that faithful monoid over the lossy hull monoid is a modeling decision, not a theorem. **Gap-preservation is INHERITED, not a novelty pillar.** The paper's defensible novelty narrows to the **Leg-A→B→C fusion + the B→C (T4) dependency**. (Scope: the *operator*, between leaves — per-leaf `[s,e)` is itself a hull of the rSVD profile, so within-leaf gap-preservation is not claimed.)
- **D1 — DONE** (`D1_fullscale.md`): both corpora acquired from BorealisAI/de-simple @ commit `b06c5b0` (commit-pinned, per-file hashes, CC BY-NC-SA, reproducible `fetch_data.sh`) — neither was local before. **Full ICEWS14 (90,730 quads)** clean-room/pinned: all backend-independent guarantees PASS at full scale (canonicality, faithful==global=100%, exact recovery, tamper, dedup, EFF); hull-loss **55.3%**. **GDELT 80k** (1.88M quads, 55% of the 3.4M corpus): same guarantees all PASS, hull-loss **85.6%**. Cross-corpus majority framing: **strictly worse on ~55–86% of relation-groupings (backend-pinned), rising with recurring-validity structure.** Full GDELT (760k unique facts) exceeds the *dense* Leg-A matrix limit (≈1.8 GB) — a representation ceiling, not correctness; sparse/streaming Leg-A is the fix.
- **Still open:** **D7** (confidence-scored facts; multi-agent concurrent-write demo), the Lean/Coq T4 fragment, the non-finite-float ingest guard (one-liner), and full-GDELT via a sparse Leg-A.

## (e) Recommended edits so the paper exactly matches what was verified
1. **"Bitemporal" now stands** (true as of v2). Refine the §7 efficiency line: `as_of` is O(log V) for current-belief and O(V) for the general bitemporal `(valid_t, tx_t)` query; note `tx` is non-addressing (in §6 / the serialization spec). The "what it knew *and when it knew it*" pitch is now backed by `as_of(valid_t, tx_t)`.
2. Report hull-loss qualitatively ("strictly worse on a majority — ~59–61% measured — of relation-groupings, rising with time-span") and state the numpy/BLAS backend (`ENVIRONMENT.md`); do not print a bare precise %. The old 65/75 figures are dropped (unrecoverable environment).
3. Keep T1/T2 as INHERITED (now cited correctly post-Related-Work-v2); keep T4 as the centerpiece labeled MEASURED (strong) unless D2 closes; label T3 novelty as open.
4. Remove all self-similarity material from code and any remaining text.
5. The §9 "all 17 checks pass" claim is supported by independent re-verification of the core (this audit), but cite the *reproducible determinism* caveat for any data-dependent number.

---
*Scope note: Part I Phases 0,1,2,4,5 complete with committed evidence; Phase 3 complete for the headline numbers (reproduction + bisection). Not done this pass: a `make reproduce` wrapper, full `mutmut` run, and all of Part II (D1–D7) — these are the prioritized "push next" list above. The triage three (−B ablation, claims matrix, this review) are complete.*
