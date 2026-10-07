# D3 — T3 Formal-Status Verdict (instruction, verbatim handoff)

**Type:** research analysis, not a benchmark.
**Engine:** `tkg_spine_v2.py` @ `40361e42b8dee2120561406dc16bbefa2a1772c655e606b7b3b440c266c2f0bf` (313 lines, compiles, clean-room 14/14).

## Stance — attempt the reduction in earnest
Do **not** assume the answer in either direction. The flattering outcome (independent ⇒ novel theorem) is the one to distrust: the task is to *genuinely try to prove gap-preservation is a corollary* of existing constructions, and report honestly whether that attempt succeeds, fails, or stalls. **Lead the verdict with whatever the attempt actually finds** — never with a position chosen in advance.

## Scope (mandatory — state it this way or not at all)
- Gap-preservation is a property of the **composition algebra**: ⊕ = set-union over leaf-anchor sets preserves the gap structure **between** composed members (disjoint stays disjoint; no hull-filling across leaves).
- It is **not** a property of any single leaf's interval. The per-leaf `[s,e)` is itself a convex hull of the rSVD activity profile (`tkg_spine_v2.py:99` → `s, e = int(active.min()), int(active.max()) + 1`), so intra-leaf gaps are filled by construction. Claiming within-leaf gap-preservation is self-refuting against Leg A.
- Argue independence about the **operator/algebra**, never about backend-specific (rSVD-derived, BLAS-sensitive) intervals.

## The reduction to attempt
Try to express between-leaf set-union gap-preservation as an instance/corollary of:
1. the **K⊗M aggregation-provenance semimodule** construction, and
2. **interval-algebra / interval-semiring** formulations (Allen's interval algebra; bitemporal-RDF).

For each, construct the mapping explicitly. If ⊕'s gap-preservation falls out as a special case of the construction's existing operations, it reduces — say so plainly. If it does not, exhibit the specific structural obstruction (what set-union preserves that the construction collapses, or vice versa).

## Verdict — labeled, leading with the finding
- **Reduces** (corollary) → narrow the paper's novelty to **T4 + the Leg-A→B→C fusion**; state gap-preservation as inherited.
- **Does not reduce** (independent) → claimable as a theorem; give the proof and the obstruction that blocks the reduction.
- **Inconclusive after a real attempt** → **CONJECTURED**, with the exact gap that stalled it.

Any of the three is an acceptable result. The only failure is asserting one without having genuinely attempted the reduction. (The prior note that it is "near-definitional" is a hypothesis to test against the semiring literature, not a license to assume the corollary either.)

## Fold in alongside
- **NaN serialization rule:** D5 found `NaN` floats serialize to `NaN` (non-strict JSON) — deterministic but out-of-spec. Document the rule in `CANONICAL_SERIALIZATION_SPEC.md` (forbid NaN in canonical input, or define its encoding).
- **T4 / `as_of` wording:** keep T4 at **MEASURED(strong)**, not PROVEN; wherever a complexity bound is asserted, state `as_of` precisely — O(log V) current-belief, O(V) for the general bitemporal `(valid_t, tx_t)` query.

## Deliverable
`verification/D3_t3_independence.md` — opening with the actual finding (reduces / does not reduce / inconclusive), the explicit reduction attempt, the labeled verdict, and the one-line edit to the paper's gap-preservation sentence so it states the between-leaves/algebra scope exactly.
