# Equivalence oracle (paper-derived, independent of the code)

Purpose: break the circularity of "spec derived from code." These cases come from the paper's semantics — *same knowledge ⇔ same label + same set of source leaves* — and are checked against BOTH the implementation and `CANONICAL_SERIALIZATION_SPEC.md`.

| # | Construction | Paper verdict | Impl result | Backing test |
|---|---|---|---|---|
| O1 | same leaf set, 2000 random ingestion orders | SAME address | 1 distinct anchor | `phase5_ablations.py` (−B), `test_T1_*` |
| O2 | same leaf set + duplicated facts | SAME address (idempotent) | identical | `test_idempotence` |
| O3 | flat compose vs deeply nested bracketing | SAME address | identical | `test_T1_order_bracketing_invariant` |
| O4 | change exactly one source fact | DIFFERENT address | changes | `test_tamper_changes_anchor`, Probe 3 |
| O5 | same leaf set, different intensional label | DIFFERENT address | changes | Probe 3 (`P3_label_matters`) |
| O6 | two ingestion paths to the same knowledge | SAME address (dedup) | equal | `test_dedup_same_set_same_anchor` |
| O7 | disjoint intervals `[0,3),[5,8)` | occupancy keeps gap; identity = leaf set | gap kept; address = leaves | Probe 2, `test_gap_preservation_*` |

**Two-sided result:** the implementation agrees with the oracle on all cases (no code finding), and the written spec can express every case (no spec-adequacy finding). The mechanical properties (determinism, injectivity) are necessary but not sufficient and are covered by `test_anchor_is_function_of_set_only` (differential oracle) + the Phase 2 mutation check.
