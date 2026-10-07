# Verification TODO (living) — artifact v1 `ae8adce0`

## Part I — COMPLETE (all evidence committed, runs green via verification/reproduce.sh)
- [x] Phase 0 — setup, freeze (v1 `ae8adce0`), determinism gate: PASS
- [x] Phase 1 — code-to-claim audit → `01_code_behavior_audit.md` (10/12 probes; F2 bitemporal mismatch)
- [x] Phase 2 — property tests (6/6) + mutation sanity (non-vacuous) + spec + oracle → `02_*`, `tests/`, `CANONICAL_SERIALIZATION_SPEC.md`, `equivalence_oracle.md`
- [x] Phase 3 — reproduction + bisection → `03_repro_log.md` (hull-loss not env-portable; cause = rSVD/numpy)
- [x] Phase 4 — claims→evidence matrix → `CLAIMS_EVIDENCE_MATRIX.md`
- [x] Phase 5 — ablations (−B decisive: 1 vs 2000; −gap; −bitemporal) → `05_ablations.md`
- [x] FINAL_REVIEW.md (triage must-finish) — refuted/at-risk first, then confirmed, deltas, push-next, paper edits
- [x] `make reproduce` → `verification/reproduce.sh`

## Findings (final)
- F1: hull-loss % not environment-portable (rSVD-derived). RESOLVED by keeping only reproducible figures (58.9%/61.1% on pinned stack) + reporting as majority; old 65/75 DROPPED (unrecoverable env). Env pinned in `ENVIRONMENT.md`.
- F2: "bitemporal" was REFUTED in v1 → **FIXED in v2 `3a8bfc50`** (bitemporal `TemporalNode`; tx excluded from anchor; full core re-passed; Phase1 14/14).
- T4 = MEASURED (strong) via −B; NOT proven (no Lean/Z3) — D2 open. T3-novelty = open (D3).
- Self-similarity code still present → strip (Directive 7) — still TODO.

## v2 status
- F2 fix applied + re-audited. Artifact v2 = `3a8bfc5089d04f8b...`. Engine bitemporal. `tx` non-addressing (verified same-fact-diff-tx→same anchor). Reproduce: `PYTHONHASHSEED=0 bash verification/reproduce.sh`.
- Remaining: Part II D1–D7 (D2 T4 proof next-highest), strip self-similarity, `mutmut` full run.

## Part II
- [x] D1 full-scale real runs → `D1_fullscale.md`: **full ICEWS14 (90,730 quads) + GDELT 80k (1.88M quads)**, both downloaded from BorealisAI/de-simple @ `b06c5b0` (commit-pinned + per-file hashes + `fetch_data.sh`), run clean-room/pinned. ALL backend-independent guarantees PASS at full scale on both. Hull-loss backend-pinned: ICEWS14-full **55.3%**, GDELT-80k **85.6%** → cross-corpus majority **~55–86%** (corpus-dependent). Full-GDELT (760k facts) > dense Leg-A limit → sparse Leg-A is the documented fix. Provenance tightened (license CC BY-NC-SA noted).
- [x] D2 prove T4 → `D2_t4_proof.md`: HARD-GATE held → **MEASURED (strong), NOT PROVEN** (Z3 sufficiency near-trivial; distinguishing conditional on SHA-256; unbounded needs induction). Upgrade = Lean/Coq non-crypto fragment.
- [x] D3 T3 formal-status → `D3_t3_independence.md`: **REDUCES → COROLLARY (argued)**. Gap-preservation = aggregation in `M=(interval-set unions, ∪)`; INHERITED, not novel. Novelty narrows to fusion + T4. Paper §2.1 updated (docx). Loose ends folded: NaN rule in spec; `as_of` O(log V)/O(V) in matrix EFF row.
- [x] D4 baselines (fair dims) → `04_comparative_baselines.md`
- [x] D5 adversarial battery (6/6) → `D5_adversarial_robustness_battery.md`
- [x] D6 perf/scaling profiling → `06_performance_scaling.md`
- [x] D7 application-fidelity → `D7_application_fidelity.md`: confidence first-class/invalidatable/bitemporal (PASS); multi-agent concurrent-write 8 writes→4 addresses, order-invariant merge, 0 reconciliation (PASS); hydrate latency 8.8µs/69µs/3.9ms @ 10/100/1000 leaves = not the bottleneck (PASS, after correcting a too-strict threshold false-alarm).
- self-similarity strip: [x] DONE (v3 `08161e36`)

## Findings (append as found)
- F1 (Phase0): hull-loss ICEWS14 58.9% measured vs 65.1% claimed — environment-sensitive (rSVD-derived). Severity: medium (reproducibility/labeling). Status: open, bisect Phase 3.
- F2 (Phase0/map): `TemporalNode` is single valid-time axis; no independent transaction/ingestion-time axis → "bitemporal" claim may be broader than code. Severity: medium (code-to-claim). Status: confirm in Phase 1.
