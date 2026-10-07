# 01 — Code-to-claim audit (artifact v1 `ae8adce0`)

Verification-by-execution: `verification/phase1_probes.py` → `verification/_phase1_out.txt`. Run with `PYTHONHASHSEED=0` **after a clean-room `.pyc` purge** (see note).

**Probe count by artifact version (NOT a contradiction — different engines):**
- **v1 `ae8adce0` (pre-F2 fix): 10/12** — the 2 MISMATCHes were the single bitemporal finding (F2).
- **v2 `3a8bfc50` / v3 `08161e36` (post-F2 fix): 14/14** — the bitemporal probe expanded to 4 sub-checks, all PASS. Confirmed on a clean-room run (caches purged) 2026-06-28; engine `tkg_spine_v2.py` sha256 `40361e42`, compiles, `Version` has `tx`.

> **Clean-room caveat (process fix).** An earlier certification of "14/14" was produced with stale `__pycache__/*.pyc` present (incl. a Jun-26 cpython-310 build of the OLD uni-temporal engine). Stale bytecode can make a script import a *different* engine than the source on disk (old `Version`, 3-arg `append` → MISMATCH + crash). `reproduce.sh` now purges all `.pyc` and runs a compile+`tx`-present gate before any test, so this can never fake a green again. The 14/14 above is a post-purge number.

One earlier MISMATCH (P5) was a *probe* bug (compared concept-anchors to leaf-set members), corrected and now PASS — recorded because the plan counts a false alarm as a failure.

| # | Claim (paper) | Code location | Probe | Status |
|---|---|---|---|---|
| 1 | Composition is canonical: order/bracketing/insertion-order independent | `compose`, `Concept.anchor` (`H` over `sorted(leaves)`) | 5000 random orders×bracketings → **1** anchor; flat==nested | **CONFIRMED** |
| 2 | CID is computed over the canonical form, not raw/insertion bytes | `canonical_bytes` (`json.dumps sort_keys`), `Concept.anchor` | hashed bytes = JSON of **sorted** leaf list (printed) | **CONFIRMED** |
| 3 | Gap-preservation: composed support is a set of intervals, gaps kept | `FractalGraph.occupancy` | disjoint `[0,3),[5,8)` → occ keeps both, gap `[3,5)` not filled; 3 recurring spans survive | **CONFIRMED** |
| 4 | The hull is a derived bound, **never** the identity | `FractalGraph.summary` vs `Concept.anchor` | `summary`=hull `(0,8)` fills gap; anchor stable & independent of hull | **CONFIRMED** |
| 5 | Tamper/identity sensitivity | `Concept.anchor` | change 1 leaf → anchor changes; reorder → same; different label → different anchor | **CONFIRMED** |
| 6 | Exact source recovery (P=R=1.0), not approximate | `FractalGraph.trace` | trace(root) == exact leaf-anchor set (extra=0, missing=0) | **CONFIRMED** |
| 7 | **Bitemporal**: valid-time and transaction/ingestion-time are independent axes; a late-arriving past-valid fact does not corrupt the frozen record | `TemporalNode`, `Version` | **v1: ❌ MISMATCH** (single axis; out-of-order append corrupts `_starts`). **v2 `3a8bfc50`: ✅ FIXED** — `Version` adds `tx`; bitemporal `as_of(valid_t, tx_t)`; late past-valid append safe; `tx` excluded from anchor (dedup preserved). Phase1 P4 now 4/4. | **✅ FIXED (v2)** |

## The one mismatch — F2 (bitemporal) — severity: medium-high (code-to-claim)
The paper/brief invoke a **bitemporal** substrate (valid-time + transaction/ingestion-time as independent axes) and assert "a late-arriving fact with past valid-time does not corrupt the frozen system-time record." The implemented `TemporalNode` is **uni-temporal**: a single ordered version chain keyed by one time value, with no stored transaction/ingestion-time and no second-axis query. Behaviorally, an out-of-order (past-valid) append corrupts the sorted-`_starts` invariant that `as_of` relies on. `audit_tests.py` already concedes the adjacent gap ("WHEN (backdating): valid_from is system-set; no trusted clock → GAP").

**This does not touch the Leg A/B/C core** (canonicality, gap-preservation, content-addressing, exact recovery all CONFIRMED). It is specifically the temporal-substrate framing.

**Recommended paper edit (for FINAL_REVIEW):** relabel the substrate as **append-only, single (valid-time) axis with O(log V) `as_of`**, and move full bitemporality (independent transaction-time, out-of-order absorption, global as-of index) to *Future Work / Limitations* — which §11 already half-concedes. Do **not** claim "bitemporal" in the abstract/§7 as implemented. Alternatively, implement the second axis (store `ingested_at`; index per axis) and re-audit — but as of v1 the claim is broader than the code.

## Confirmed-good (the load-bearing core)
Legs A/B/C behave as the paper says: canonical composition is genuinely order/bracketing-invariant, the CID is over the sorted canonical leaf set, gap-preservation is real (and the lossy hull is correctly quarantined to a derived view), tamper-evidence and exact source recovery hold. These are the claims T4 depends on, and they pass under adversarial execution.
