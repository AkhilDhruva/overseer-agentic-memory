# D1 — Full-scale real runs (artifact v3 `08161e36`, engine `40361e42`)

Converts "real but small" → "real and complete." Clean-room (`.pyc` purged), `PYTHONHASHSEED=0`, **backend-pinned** numpy 2.4.6 / scipy-openblas 0.3.31 with `OPENBLAS_NUM_THREADS=1` (so the rSVD-derived numbers are a stable pinned figure, per the F1 resolution).

## Data provenance (newly acquired — was NOT local before D1)
Only 3.8k/7.7k slices existed locally; the full corpora were downloaded **2026-06-29** from the canonical public TKG benchmark **BorealisAI/de-simple** (Goel et al., "Diachronic Embedding for Temporal Knowledge Graph Completion," AAAI 2020), pinned to an **exact immutable commit** so the raw URLs cannot drift:

- **Repo / commit:** `github.com/BorealisAI/de-simple` @ `b06c5b00b41d29015507c44b5253fc43def3996d`
- **Raw URL pattern:** `https://raw.githubusercontent.com/BorealisAI/de-simple/b06c5b0…/datasets/{icews14,gdelt}/{train,valid,test}.txt`
- **License (redistribution):** **CC BY-NC-SA 4.0 — NON-COMMERCIAL.** Research/verification use only; commercial use must clear the original sources' terms.
- **Underlying sources:** ICEWS — Boschee et al., *ICEWS Coded Event Data*, Harvard Dataverse; GDELT — *The GDELT Project*, gdeltproject.org (numeric-ID TKG subset: 500 entities / 20 relations).
- **One-command reproducible acquisition (verifies every hash):** `bash verification/fetch_data.sh`

**Per-file integrity (sha256, first 16 hex):**
| split | lines | sha256(16) | | assembled corpus | quads | sha256(16) |
|---|---|---|---|---|---|---|
| icews14/train | 72,826 | `a6c7922dcbe406b3` | | **`icews14_full.tsv`** | **90,730** | `f67d5d04507dfb65` |
| icews14/valid | 8,941 | `23dfa5cd6f3bb542` | | | | |
| icews14/test | 8,963 | `50d53602409a3dba` | | | | |
| gdelt/train | 2,735,684 | `b327b0988ffb1771` | | **`gdelt_full.tsv`** | **3,419,604** | `534e1443a7046694` |
| gdelt/valid | 341,960 | `237b630eec6ce64e` | | | | |
| gdelt/test | 341,960 | `247e56665859eb27` | | | | |

## ICEWS14 — FULL (90,730 quads; 50,295 unique facts; 230 relations; 365 days) ✅
Run: `python run_on_tkg.py icews14_full.tsv --k 8 --max-facts 200000` → `verification/D1_icews14_full.txt`. **`capped=False`** (nothing dropped — genuinely full scale). Wall ≈ 119 s.

**Backend-INDEPENDENT structural guarantees — all PASS at full scale (24× the prior 3.8k slice):**
| Guarantee | Result |
|---|---|
| B1 canonicality (10,000 random builds → 1 anchor) | PASS |
| B2 commutative / associative / idempotent (3,000 triples) | PASS |
| **faithful == global optimum** | **100.0%** |
| B3 faithful identity lossless | PASS |
| C1 tamper re-anchors branch+root; disjoint branches unchanged; exact trace-back | PASS |
| C2 dedup (same facts, any order → same anchor) | PASS |
| EFF build O(1)/node, as_of O(log V) | PASS |

These are integer/set/SHA-256 facts — they reproduce exactly and are unaffected by scale or BLAS.

**Backend-RELATIVE (rSVD-derived, pinned stack):**
- rSVD vs optimal rank-k: **1.0036** (0.36% above optimal).
- **hull-loss (backend-pinned): 55.3%** of relation-groupings strictly worse (mean 1.119×, max 2.779×); component↔relation purity 16.1%.

**The majority claim, now backed at full scale and across domains.** Backend-pinned hull-loss across corpora: ICEWS14-slice 58.9% / ICEWS-decade 61.1% / **ICEWS14-full 55.3%** / **GDELT-80k 85.6%**. The precise % is backend-sensitive (F1) and corpus-dependent (it grows with how much recurring/disjoint validity structure the relations carry — minimal for ICEWS political events, heavy for GDELT's 20 high-frequency relations). The robust, honest claim: **"a hull-as-identity store is strictly worse on a majority of relation-groupings — ~55–86% across ICEWS14 and GDELT on the pinned stack, rising with the corpus's recurring-validity structure."** Report it as that majority/range with the backend stated — never as a bare precise %.

## GDELT — scale limit + capped run
**Honest scale finding:** GDELT is **3.4M quads → 760,682 distinct (s,r,o) triples**. The engine's Leg-A representation is a **dense** facts×time matrix; at full scale that is 760k×300 float64 ≈ 1.8 GB plus a full SVD — **beyond this machine's practical limit**. This is a *representation* bottleneck in Leg A (the dense E×T matrix), not a flaw in Legs B/C: the structural guarantees are computed over leaf-sets and are **representation-independent**, so they hold regardless of how signatures are produced. A sparse/streaming Leg-A (truncated/randomized SVD over a sparse tensor, or tensor-train) is the documented fix (ties to D6 / future work).

**Capped run** (top-**80,000** most-active of 760,682 triples — which still carry **1,877,600 quads = 55%** of the full corpus, i.e. the high-activity core, `capped=True`, honestly labeled). Run: `--max-facts 80000`, clean-room/pinned. Wall ≈ 988 s (dominated by the pure-Python ingest of 3.4M lines — the same dense-Leg-A bottleneck).

| GDELT 80k (1.88M quads; 20 relations; 368 days) | |
|---|---|
| **Backend-independent guarantees — ALL PASS** | B1 canonicality (10k→1 anchor), B2 laws, **faithful==global=100%**, B3 lossless, C1 tamper/disjoint/trace-back, C2 dedup, EFF |
| rSVD vs optimal | 1.0027 |
| **hull-loss (backend-pinned)** | **85.6%** (mean 1.134×, max 1.627×); purity 31.4% |

GDELT confirms every structural guarantee on a second, larger, numeric-ID, different-domain corpus — and its hull-loss (**85.6%**) is far higher than ICEWS (55–61%) because its 20 high-frequency relations carry many more recurring/disjoint validity spans, exactly the regime a convex hull destroys. This *strengthens* the qualitative claim while showing its magnitude is corpus-dependent.

## Verdict
ICEWS14 is now **real and complete**: every backend-independent guarantee holds at full scale (90,730 quads), and the backend-relative hull-loss is a stable pinned majority (55.3%). **GDELT** confirms every guarantee on a second, larger, numeric-ID corpus (80k facts / 1.88M quads), with an even higher hull-loss (85.6%), and surfaces the honest **dense-Leg-A scale ceiling** (760k unique facts ≈ 1.8 GB) as a *representation* limit, not a correctness one — the structural guarantees are representation-independent and held at every scale tested. This is pure hardening of an already-honest claim surface; nothing here changes the (now narrowed, D3) novelty claim.

**Reproduce:** `bash verification/fetch_data.sh` (acquires + hash-verifies both corpora), then `PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 python run_on_tkg.py icews14_full.tsv --k 8 --max-facts 200000` (and `gdelt_full.tsv --max-facts 80000`).

## Open follow-ups (logged, not blocking)
- **Sparse/streaming Leg-A** to run full GDELT (760k facts) without the dense E×T matrix — the one representation upgrade that lifts the scale ceiling (ties to D6 / Part-5 backlog).
- These large corpora (`icews14_full.tsv` 5.0 MB, `gdelt_full.tsv` ~96 MB) are now in the project dir; `gdelt_full.tsv` is large — consider gitignoring or storing out-of-tree.
