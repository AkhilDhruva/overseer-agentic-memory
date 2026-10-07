# 04 — Comparative baselines on FAIR dimensions (D4)

**Artifact:** TKG Spine **v2 `3a8bfc50`** (`ARTIFACT_TREE_HASH 3a8bfc5089d04f8b...`).
Engine under test: `tkg_spine_v2.py`, per-file `sha256 40361e42b8dee212...` (identical to the
hash recorded for the v2 artifact in `verification/_srcfiles_v2.sha256` — the engine is at the
pinned v2 state; only sibling `.py` files, excluded from this audit, have drifted the tree hash).

**Method.** Every number below comes from `verification/d4_fair_dimensions.py`, run as
`PYTHONHASHSEED=0 python verification/d4_fair_dimensions.py`. Structural/integer/hash results
are deterministic across re-runs (verified twice); only the DIM6 wall-clock latencies vary run to
run (reported with that caveat). **No link-prediction MRR is computed — out of scope by directive.**

**Honesty boundary (read this first).** TerminusDB, Datomic, XTDB, IPLD, and Zep are **NOT
installed in this environment**, so they are **NOT re-run here**. The comparison table compares the
TKG Spine's *measured* behavior against the incumbents' **documented** behavior, with each
incumbent's relevant limitation cited to its design/docs. This is a documented-capability
comparison, not a head-to-head benchmark, and is labeled as such everywhere below.

---

## Part 1 — MEASURED engine behavior (executed)

Source population: a planted synthetic TKG tensor (60 facts × 48 time steps, rSVD rank `k=6`,
six **disjoint** planted temporal windows → recurring motifs *with gaps*). Planted structure means
the ground-truth leaf set of every composed concept is known, enabling exact differential checks.
All 60 leaves produced distinct anchors (no rSVD row collisions in this build).

| # | Fair dimension | What was measured (executed probe) | Result | Verdict |
|---|---|---|---|---|
| **D1** | **Exact-source recovery** | 2000 random concepts from known leaf subsets; `trace(c)` vs ground-truth set | **2000/2000 = 1.0000** exact (precision = recall = 1.0) | **CONFIRMED** |
| **D2** | **Merge-order CID stability** | compose the *same* 12-leaf set in **5000** random orders × random binary bracketings (fixed top label) → count distinct anchors | **1** distinct anchor (5000→1). Control: different top label ⇒ different anchor (True) | **CONFIRMED** |
| **D3** | **Gap-preserving temporal accuracy** | 500 random disjoint-interval concepts; `occupancy()` integer point-set vs **independent** per-leaf oracle; and whether `summary()` hull strictly over-fills | occupancy == oracle **500/500**; hull strictly over-fills **498/500** (the 2 exceptions are genuine *no-gap* 2-leaf cases sharing one window — verified, not a defect) | **CONFIRMED** |
| **D4** | **Tamper detection** | 1000 trials: 3-level tree, mutate one leaf in branch A → check every ancestor re-anchors AND unrelated branch B is untouched | detected at all ancestors **1000/1000**; collateral changes **0/1000**; `verify_leaf(present)=True`, `verify_leaf(forged)=False` | **CONFIRMED** |
| **D5** | **Point-in-time reconstruction (bitemporal `as_of`)** | append 3 in-order beliefs, then a **late, out-of-order, past-valid correction** (tx=4, valid [120,180)); reconstruct belief held as of `(valid_t, tx_t)` | fast-path `as_of` 4/4 correct; `as_of(150, tx≤3)='v_at_100'` (history not corrupted), `as_of(150, tx≤4)='correction_120_180'`, `as_of(190, tx≤4)='v_at_100'`; tx excluded from anchor (tx=1 vs tx=9 ⇒ same anchor) | **CONFIRMED** |
| **D6** | **Verification latency (re-hash a concept)** | wall-clock to recompute `Concept.anchor` (full canonical re-hash, no caching) across leaf-set sizes | 1→**3.6 µs**, 10→**5.9 µs**, 100→**38 µs**, 1k→**0.38 ms**, 10k→**5.5 ms** (≈ linear in leaf count); single-leaf `verify_leaf` **≈0.1 µs** | **CONFIRMED** |

### D5 detail (the bitemporal claim, audited adversarially)
The v1 audit flagged the temporal layer as uni-temporal (F2). The v2 engine fixes this: a late,
out-of-order, past-valid append flips the node off its monotonic fast-path and onto the O(V) scan
path, and **earlier reconstructions are unchanged** (`as_of(150, tx≤3)` still returns the
pre-correction belief). Transaction-time is *excluded* from the content anchor, so the same
world-fact ingested at different times keeps one address (dedup preserved). Honest complexity:
current-belief `as_of` is O(log V); the general bitemporal point query is an O(V) scan (interval
index = future work).

### D2/D4 detail (identity semantics, checked separately)
An adversarial check confirmed identity = **leaf-set + top-level label only**: internal/intermediate
composition labels do **not** leak into the final anchor (`compose(compose(a,b,label='internal'),c,
label='top')` == `compose(compose(a,b),c,label='top')`). This is the correct free-semilattice
behavior and is what makes the 5000→1 stability and the clean tamper localization hold.

---

## Part 2 — Comparison vs incumbents (DOCUMENTED behavior, not re-run here)

> ⚠️ **Not benchmarked here.** TerminusDB / Datomic / XTDB / IPLD / Zep are not installed in this
> environment. The cells below state each system's **documented** behavior on the fair dimension and
> cite the design property that limits it. The TKG Spine column is the **measured** result from Part 1.

| Fair dimension | **TKG Spine (measured)** | TerminusDB | Datomic | XTDB | IPLD | Zep |
|---|---|---|---|---|---|---|
| **Exact-source recovery at a *summary/concept* node** | trace = exact leaf set, **1.0** (D1) | Recovers prior *commit/revision* state, not a decomposition's contributing leaf set — provenance is **revision/diff-level**, not composition-summary-level | Time-travel to a past DB value via `t`/`as-of`; recovers facts, but a derived aggregate is **not addressable to its source datoms by content** | Bitemporal history of documents/facts; same gap — no content-addressed *decomposition* provenance | Recovers a block by CID, but a summary that loses leaves is a **different CID with no link back** to constituents unless you author a DAG yourself | **Episode/edge** retrieval; documented provenance is **summary/fact-level, not episode-exact** for derived memory |
| **Merge-order CID stability (canonical composition)** | 5000 orders → **1** anchor (D2) | Content hashing is at **revision/byte/layer** granularity; no canonical *set-union composition* operator → merging in different orders need not yield one address | **No content-addressed composition**; entity ids + tx ordering, not an order-invariant CID over a derived set | Same — **no canonical composition CID** | CID is over **serialized bytes**; `{a,b}` vs `{b,a}` serializations differ unless *you* impose canonical ordering (e.g. DAG-CBOR sorting) — not a set-union concept identity | No CID/composition algebra; memory is **mutable summaries**, no order-invariant content identity |
| **Gap-preserving temporal query (disjoint intervals)** | occupancy keeps gaps 500/500; hull quarantined to a derived bound (D3) | Stores discrete facts/intervals; **no built-in gap-preserving *aggregate*** distinct from a lossy hull — gap fidelity is the app's job | Discrete facts over time; **no native interval-union with gap preservation** as a first-class summary | Bitemporal intervals stored; **no gap-preserving composite occupancy** primitive | Raw blocks only — **no temporal-interval semantics at all** | Temporal memory exists, but documented retrieval favors **recency/relevance summaries**, not exact gapped-interval reconstruction |
| **Tamper detection over *meaning* (ancestor re-anchors)** | mutate leaf → all ancestors change, unrelated untouched, **1000/1000** (D4) | Strong **commit-level** integrity (immutable revisions, hash-linked), but tamper-evidence is over **bytes/revisions**, not over a *semantic* composition Merkle-DAG | Immutable log; integrity at **datom/tx** level, **not** a per-concept Merkle anchor that localizes which derived node changed | Immutable history; same — integrity is **log-level**, not composition-meaning-level | Tamper-evident at the **byte/block** level (that *is* the model); but it does **not** model a concept whose identity is its leaf-meaning set | **No cryptographic tamper-evidence** documented for derived memory; summaries are mutable |
| **Point-in-time reconstruction (bitemporal `as_of`)** | bitemporal `as_of(valid,tx)`, late past-valid correction safe (D5) | **Bitemporal** as-of supported (a documented strength) | **Time-travel** `as-of`/`since` (documented strength; valid-time added later) | **Bitemporal** is XTDB's headline feature (documented strength) | None natively — IPLD is acyclic content storage, not a temporal DB | Has **temporal memory**, but documented as relevance/recency retrieval, not exact bitemporal point queries |
| **Verification latency (re-hash to confirm a CID)** | 3.6 µs (1) → 5.5 ms (10k leaves); 0.1 µs single-leaf (D6) | Verifying a revision hash is cheap, but there is **no concept-level CID** to re-hash for a derived summary | No content-addressed concept to re-verify by re-hash | Same | Re-hashing a block CID is cheap and is the native operation — but it verifies **bytes**, not a leaf-meaning set | No CID; "verification" is not a documented operation on memory |

### Where the construct genuinely *wins* vs each incumbent (documented gaps it fills)
- **vs Zep:** Zep's documented provenance/retrieval is **summary/fact-level**, not **episode-exact** back to the contributing items. The Spine's `trace()` is exact-to-the-leaf (D1 = 1.0).
- **vs TerminusDB & IPLD:** both content-address at **revision/byte** granularity. Neither defines an **order-invariant, set-union composition identity**; the Spine's anchor is invariant over 5000 build orders (D2 = 1).
- **vs Datomic & XTDB:** both are strong **bitemporal** stores but have **no canonical composition** — no content-derived address for a *derived/aggregated* concept, hence no semantic-Merkle tamper localization (D4 = 1000/1000, 0 collateral).
- **Across all five:** none documents a **gap-preserving composite occupancy** that is held *separate* from a lossy hull bound; the Spine keeps the hull strictly demoted to a derived summary (D3: hull over-fills 498/500, occupancy never does).

### Where the construct does **not** lead (honest)
- **Bitemporal `as_of` itself** is a documented strength of Datomic and **XTDB** (XTDB's headline
  feature). The Spine's D5 result *matches* mature incumbents on the point-query semantics; its
  *added* value is coupling bitemporality to the content-addressed composition layer, not the
  bitemporal query in isolation. And the Spine's general bitemporal query is **O(V) scan**, weaker
  than a production interval index.
- **Byte/revision tamper-evidence** is fully covered by TerminusDB and IPLD; the Spine's novelty is
  tamper-evidence over **meaning** (the leaf-set), not raw bytes — a *different* axis, not a strictly
  larger one.
- These are **documented-behavior** comparisons. A real head-to-head would require installing and
  configuring each system; that was explicitly out of scope and is **not** claimed here.

---

## Reproduction
```
PYTHONHASHSEED=0 python verification/d4_fair_dimensions.py
```
Deterministic across runs for all D1–D5 structural results (verified twice). D6 latencies are
wall-clock and vary modestly run to run (e.g. 10k-leaf re-hash measured 5.42–5.78 ms across two
runs); the scaling shape (≈linear in leaf count) is stable.
