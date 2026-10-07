# 05 — Ablations (artifact v1 `ae8adce0`)

Run: `PYTHONHASHSEED=0 python verification/phase5_ablations.py` → `verification/_phase5_out.txt`.

## −B (canonical composition removed) — THE load-bearing experiment ✅
Replace the canonical merge (`H` over the **sorted** leaf set) with a realistic order-sensitive fold (`acc = H(prev, next)` left-to-right — what a system without a canonical normal form would do).

| Same 12-leaf concept, 2000 random ingestion orders | Distinct summary addresses |
|---|---|
| Canonical (Leg B present) | **1** |
| −B (order-sensitive merge) | **2000** |

Dedup of identical knowledge across two random orders: canonical = **True**, −B = **False**.

**Conclusion (MEASURED, strong):** canonical composition is *necessary* for a stable, de-duplicating summary address. Without Leg B, the same concept receives a different content address for every ingestion order, so Leg C's content-addressing of *composed* summaries silently breaks. This is the experimental form of the B→C dependency that T4 formalizes — the paper's central fusion claim, now demonstrated, not asserted.

## −gap (collapse intervals to a hull) ✅
Concept = `{A:[0,3), B:[5,8)}`, idle gap `[3,5)`. Point-in-time membership:

| t | faithful (truth) | hull | |
|---|---|---|---|
| 1 | True | True | |
| 4 | **False** | **True** | ← hull WRONG (t in the filled gap) |
| 6 | True | True | |

**Conclusion (MEASURED):** a hull-as-identity store returns a wrong point-in-time answer for any timestamp in a filled gap. Framed as correctness (one wrong membership = wrong answer), not coverage. This is T3's practical value.

## −bitemporal (single time axis) — see Phase 1 Probe 4
The engine is uni-temporal; a late-arriving past-valid append corrupts the `as_of` ordering invariant (`_starts` becomes unsorted). Demonstrated in `phase1_probes.py` Probe 4. This is finding **F2** (the bitemporal claim is broader than the code).

## Stop-and-flag checks (from the plan)
- "−B ablation does not destabilize CIDs" → **did not trigger**; −B destabilized 1→2000. Dependency demonstrated. ✅
- "Exact source recovery not 1.0" → **did not trigger** (Phase 1 P5: exact). ✅
- "Any canonical path shows order-dependence / any gap-preserving path hulls" → **did not trigger** (Phase 1 P1–P4). ✅
