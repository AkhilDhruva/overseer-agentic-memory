# 00 — Module map (artifact v1 `ae8adce0`)

The white paper ("TKG Spine V2") is implemented by **`tkg_spine_v2.py`**. `fractal_backbone.py` is an earlier/parallel formulation with a different identity model (see note). The pipeline/metrics live in `run_on_tkg.py`.

| Concern | File · symbol | Notes |
|---|---|---|
| **Leg A** decomposition signatures | `tkg_spine_v2.py` · `randomized_svd`, `signatures_from_tensor` | HMT rSVD of fact×time matrix → `Signature(s,e,v,component,anchor)`. `[s,e)`=temporal support of rank-k reconstruction; `v`=energy; `anchor`=H(rounded embedding row). Older variant: `tkg_svd_bridge.py`. |
| **Leg B** canonical composition `⊕` | `tkg_spine_v2.py` · `Concept`, `compose`, `FractalGraph.cluster` | A `Concept` IS a `frozenset` of leaf anchors. `compose` = set union. Identity = `anchor` over **sorted** leaves. |
| **Leg C** Merkle provenance / CID | `tkg_spine_v2.py` · `H`, `canonical_bytes`, `Concept.anchor`, `FractalGraph.trace`, `verify_leaf` | `anchor = H({schema,label,leaves:sorted(L)})`. `trace` returns sorted leaf set. |
| Serialization (keystone for T4) | `tkg_spine_v2.py` · `canonical_bytes`, `H` | `json.dumps(obj, sort_keys=True, separators=(",",":"), ensure_ascii=False)` → utf-8 → sha256 (hex). |
| Temporal layer | `tkg_spine_v2.py` · `TemporalNode` (`append`,`as_of`), `Version`, `AddressRegistry` | **SINGLE valid-time axis** (`valid_from`/`valid_to`), append-only, `as_of` via bisect. ⚠ NO independent transaction/ingestion-time axis — see Phase 1 mismatch. |
| Gap-preserving view (T3) | `tkg_spine_v2.py` · `FractalGraph.occupancy` (faithful interval set) vs `FractalGraph.summary` (hull `[minS,maxE,sumV]`, "never the identity") | Identity keeps full leaf set; hull is a derived bound only. |
| Pipeline + metrics | `run_on_tkg.py` | ingest→Leg A→build hierarchy→B1/B2 invariance→B3 hull-loss→C tamper/dedup/trace→efficiency→(self-similarity block — must be removed, see Directive 7). |
| Ingest | `tkg_ingest.py` · `load_quadruples` | TSV→fact×time matrix; `max_facts` cap (default 4000). |
| Audit ledger (compliance) | `audit_tests.py` · `AuditLedger` | Hash-chained log; honestly enumerates gaps the bare engine does NOT catch (re-hash, deletion, backdating, omission, authorship). |
| Stress baselines | `stress_test.py`, `tkg_scheduling.py` | 30k random WIS instances: convex-hull suboptimal 90.7%, worst 3.17×. |

**Identity-model note (important for the audit):** in `tkg_spine_v2.py` the canonical identity is the **sorted leaf-anchor set only** — gap-preservation (T3) is therefore a property of the *recoverable* `occupancy()` view (the full leaf set is retained, so the exact gapped interval union is always reconstructible), not of the hash input itself. `fractal_backbone.py` differs: there the occupancy interval-set is part of the signature/cid. The paper follows the `tkg_spine_v2.py` model.

**Self-similarity (Directive 7):** present in `run_on_tkg.py` (CR_fine/CR_coarse/box-counting block, ~lines 202–221) and `fractal_experiment.py`. Slated for removal/strip per the plan.
