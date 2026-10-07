# D3 — T3 formal status. VERDICT: **REDUCES → COROLLARY (argued)**

Engine: `tkg_spine_v2.py` `40361e42` (analysis, not a run). This is a structural/mathematical argument, so it earns **"argued,"** not a machine-checked theorem label — same gate as T4.

## The finding, first (not the flattering one)
I tried in earnest to reduce between-leaf gap-preservation to the aggregation-provenance (K⊗M) construction. **The reduction goes through cleanly.** Gap-preservation is *not* an independent theorem: it is aggregation provenance (Amsterdamer–Deutch–Tannen 2011; Green et al. 2007) instantiated with one specific value monoid — the commutative, idempotent monoid of **interval-set unions**. The only "novelty" in it is the *choice* of that faithful monoid over the lossy convex-hull monoid, which is a modeling decision, not a result. **→ The paper must present gap-preservation as inherited, and narrow its novelty to T4 + the Leg-A→B→C fusion** (both already established).

## T3 stated precisely (and correctly scoped)
- **Scope: the operator/algebra, between leaves.** `⊕` = set-union over leaf-anchor sets. Claim: composing concepts preserves the gap structure *between* members — disjoint leaf supports stay disjoint; the composed temporal support is the exact set-union `⋃ᵢ [sᵢ,eᵢ)` kept as canonical disjoint intervals, **not** collapsed to the convex hull `[min sᵢ, max eᵢ)`.
- **NOT a per-leaf claim.** Each leaf's `[s,e)` is itself the hull of the rSVD activity profile (`tkg_spine_v2.py:99`, `s,e = active.min(), active.max()+1`), so intra-leaf gaps are filled by construction. Within-leaf gap-preservation is *false* and is not claimed; asserting it would be self-refuting against Leg A.
- **Equivalence preserved by `occ`:** two concepts have the same occupancy iff they cover the same point-set in ℝ — the finite-union-of-intervals lattice under `∪`, a strictly finer equivalence than the convex-hull lattice under hull-join.

## The reduction to K⊗M, constructed explicitly
ADT aggregate-provenance: tuples annotated by a provenance semiring `K`; an aggregate computes, per group, a value in a **commutative monoid `(M, ⊕_M, 0_M)`**; the annotated aggregate lives in the semimodule `K⊗M`, and ADT prove (i) aggregation commutes with semiring homomorphisms and (ii) exact source provenance is retained — **for any commutative monoid `M`.**

Mapping:
| Spine | K⊗M instance |
|---|---|
| leaf `i` | a tuple |
| leaf occupancy `{[sᵢ,eᵢ)}` | its value `mᵢ ∈ M` |
| **`M`** | **`(finite unions of half-open intervals, ∪, ∅)`** — commutative, associative, **idempotent** join-semilattice |
| leaf anchor | provenance token in `K` (which-provenance / free idempotent semiring over anchors) |
| `⊕` (compose) | aggregation `⊕_M` over the members: `occ(⊕ Xⱼ) = ⋃ⱼ mⱼ` |
| `trace()` (source set) | the `K` component of the `K⊗M` aggregate |

Under this mapping **every component of T3 is an instance of an existing result**:
- *gap-preservation* = the monoid operation is set-union `∪`, not hull-join. ADT places **no** constraint forcing `M` to collapse; the interval-set monoid is a perfectly valid commutative monoid, so this is just "which `M`."
- *order/bracketing invariance* = commutativity + associativity of `⊕_M` (monoid axioms) = T1 (already inherited, CRDT/semilattice).
- *exact source retention under composition* = ADT's provenance theorem = T2 (already inherited).

## The one candidate obstruction — and why it fails (so: no independence)
**Steelman for INDEPENDENT:** "standard aggregates (SUM/MAX/COUNT) collapse a bag to a *scalar*; gap-preservation keeps a structured *set* — that's richer than aggregation." 
**Why it fails:** ADT's `M` is *any* commutative monoid; nothing requires `M` to be scalar-valued or to reduce cardinality. The aggregate is a single monoid *element*, and for the interval-set monoid that element *is* a gap-preserving set. SUM uses `(ℝ,+)`; occupancy uses `(interval-sets, ∪)` — ADT treats them uniformly. The convex-hull "smearing" the Spine rejects is itself just a *different, lossy* monoid `M' = (intervals, hull-join)` — also admissible in ADT, but non-injective on the point-set. So "gap-preserving vs hull" is a choice between two admissible monoids `M` (faithful) and `M'` (lossy), and ADT proves the provenance/canonicality result for **both**. Nothing about T3 escapes the framework's generality. **No structural obstruction exists → it reduces.**

## Interval-algebra / Allen — separate axis, not an independence rescue
Allen's interval algebra is qualitative reasoning over **convex** intervals (13 relations); it is not an aggregation framework and does not natively represent a non-convex union-of-disjoint-intervals object. So vs Allen, the Spine uses a *different representation* (gap-sets), but that is not "independence from aggregation provenance" — Allen simply isn't the competitor for the aggregation question. Interval/temporal **semirings** (a semiring whose additive operation is `∪` over interval-sets) collapse to the same conclusion as K⊗M via Green et al.: covered, not independent. Bitemporal-RDF stores intervals but provides no canonical gap-preserving *composition* algebra — again a representation difference, not a theorem the Spine lacks.

## Verdict (labeled)
- **REDUCES → COROLLARY (argued).** Between-leaf gap-preservation is aggregation provenance with `M = (interval-set unions, ∪)`. Epistemic status: a sound *reduction argument* (explicit mapping + monoid axioms), **not** machine-checked — to make it airtight one would formalize "the interval-set-union monoid is an admissible ADT aggregation monoid and `occ` is its aggregation" in a proof assistant; that is overkill for a negative-novelty result, and the argument already suffices to forbid claiming T3 as novel.
- **Consequence:** gap-preservation is **INHERITED**, not a novelty pillar. The paper's defensible novelty is the **Leg-A→B→C fusion + the B→C (T4) dependency** (T4 = MEASURED-strong, modulo SHA-256). This matches the draft's existing honest hedge — D3 converts the hedge into a stated result.

## One-line paper edit (gap-preservation sentence, between-leaves/algebra scope)
Replace any "we prove gap-preservation" framing with:
> *Between-leaf gap-preservation is **inherited**: it is aggregation provenance (Amsterdamer–Deutch–Tannen; Green et al.) instantiated with the commutative-idempotent monoid of interval-set unions `(∪, ∅)`. Choosing this faithful monoid over the lossy convex-hull monoid is a modeling decision, not a theorem; the paper's novelty is the decomposition→composition→content-address fusion and the canonical-composition-enables-content-addressing (B→C) dependency.*
