# 02 — Math & algorithm verification (artifact v1 `ae8adce0`)

Property/metamorphic/differential tests + mutation sanity. All MEASURED (strong) — **not** proofs.

## Suite: `tests/test_spine_properties.py` (Hypothesis) — `6 passed`
Run: `PYTHONHASHSEED=0 python -m pytest tests/test_spine_properties.py -q`

| Property | Test | Cases | Result |
|---|---|---|---|
| T1 order/bracketing invariance | `test_T1_order_bracketing_invariant` | 400 random sets × random perm+bracket | PASS |
| Idempotence | `test_idempotence` | 300 | PASS |
| Dedup (set, not order) | `test_dedup_same_set_same_anchor` | 300 | PASS |
| Tamper-evidence | `test_tamper_changes_anchor` | 300 | PASS |
| Gap-preservation vs independent point-set oracle | `test_gap_preservation_matches_pointset_oracle` | 400 random interval sets | PASS |
| Differential: anchor = f(set) only | `test_anchor_is_function_of_set_only` | 300 | PASS |

The gap-preservation test compares `occupancy()` to an **independent brute-force point-set oracle** (covered integer points from the raw intervals) — a true differential check, and asserts `occ ⊆ hull` (hull is a strict over-approximation when gaps exist).

## Mutation sanity: `verification/phase2_mutation_check.py` — NON-VACUOUS
| Injected mutant | Test predicate that should catch it | Caught? |
|---|---|---|
| constant hash (`H→"CONSTANT"`) | tamper predicate (changed leaf ⇒ changed anchor) | YES |
| order-sensitive identity (insertion-order fold) | T1 predicate (reorder ⇒ same anchor) | YES |
| control: real implementation | both predicates | PASS |

Proves the suite catches the two bugs that would most plausibly hide in a "canonical, tamper-evident" engine, so the green suite is meaningful.

## Decomposition numerics (Leg A)
- rSVD-vs-optimal rank-k (Eckart–Young) ratio measured **1.0046–1.0048** on real ICEWS (claimed ~1.0055). Near-optimal; minor delta attributable to numpy version. MEASURED.
- Component↔relation purity **16.6–17.7%** (claimed ~17%) — reproduces; honestly modest, framed as reproducible identity not semantic clustering. MEASURED.

## Not done here (labeled honestly)
- **T4 mechanical proof** (Lean/Coq compile or Z3 unsat-on-negation): NOT attempted in this pass → T4 stays **MEASURED (strong)** / `CONJECTURED` for formal status, never `PROVEN`. See FINAL_REVIEW "what to push (D2)".
- `mutmut`/`cosmic-ray` full mutation run: substituted by the targeted 2-mutant sanity check above (budget). A full run is a future hardening step.
