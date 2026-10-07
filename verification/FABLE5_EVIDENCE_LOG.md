# FABLE 5 — Fix + Clean Verification Run: Evidence Log

**Date:** 2026-07-02 · **Operator:** Fable 5 (Claude) · **Protocol:** `Fable5_Verification_Run_Instructions.md` as corrected by `Fable5_Verification_REVIEW_and_Protocol.md` (Part D). Every number below comes from an executed, logged run on this machine; raw outputs are in `verification/_fable5_*.txt`. Nothing here is asserted from memory.

---

## 0. Environment block

| Item | Value |
|---|---|
| Engine (v2.1, this run) | `tkg_spine_v2.py` sha256 **`2bd6c2a3858c07255c37f2007ceeed12190f1e1e3dd132bf50817f3a95161ed0`** (332 lines; compiles) |
| Engine (audited v2/v3 baseline) | sha256 `40361e42b8dee2120561406dc16bbefa2a1772c655e606b7b3b440c266c2f0bf` — identity asserted at run start (`sha256sum`, match confirmed) before any change |
| Tree hash (v4) | `cddc12eea99542d6d3fdd0b427df823d17fa9f5e55db5b717324ca3ddc96809a` (sha256 over sorted `*.py` per-file hashes) |
| Python | 3.11.5 (C:\Python311, MSC v.1936 64-bit) |
| numpy / scipy | 2.4.6 / 1.17.1 — **matches the pinned stack** (`ENVIRONMENT.md`: scipy-openblas 0.3.31.188.0) |
| Determinism knobs | `PYTHONHASHSEED=0`, `OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1`; script-internal seeds pinned |
| Clean room | all `*.pyc` / `__pycache__` purged before runs; compile gate passed (`python -m py_compile`) |
| Epoch artifact (E4) | `verification/_fable5_epoch_artifact.npz`, sha256 `299187b0052bee4f…` (persisted; signatures reproduce from it) |
| Data | `icews14_full.tsv` sha256 `f67d5d04507dfb65…` (90,730 quads); `gdelt_full.tsv` sha256 `534e1443a7046694…` (3,419,604 quads) — hash-verified before the D1 re-runs |

## 1. Fixes applied (with what changed)

**Reconciliation first (Part B of the review):** the instruction file's §1 label fixes (Theorem 2 "syntactic undecidability" retitle; M4-lemma → COROLLARY), Axiom-U naming, TKG:BODY/U+001F/NFC serialization, compliance gate `V(x,σ)`/`recompose_filtered`, and the legal/annotation demo target **do not exist in the paper/engine artifact** — no PASS/FAIL is reported for them against `main.tex` or `tkg_spine_v2.py`. **Resolution (later this run):** their real target surfaced — the note-spine artifact `2026-07-01_TKG_Inferred_vs_Verified_Structure.md` ([2,9,3,1]), supplied after the review was written. Both §1 label fixes were applied there as version d=2: see `TKG_node_2.9.3_v2/` (Theorem 2 retitled to "Compliance is underdetermined by the artifact (spine-relativity)"; M4 lemma relabeled COROLLARY; matrix_id `f3a56609…` recomputed by executed SHA-256, H-check PASS via `verify_2932.py`; T-invariant executed True; A/L pending spine reconciliation per the artifact's own M5). The three fixes real for the paper/engine artifact:

1. **B→C "necessary and sufficient" overclaim — FIXED** in `main.tex` (abstract + contribution paragraph) and `CONSOLIDATED_STATUS.md` §1. New wording: canonical composition is **necessary** for a stable, de-duplicating summary address (−B ablation) and **sufficient by construction, modulo SHA-256 collision-resistance** (the distinguishing half). T4 stays **MEASURED (strong)** — the passing tests below do NOT promote it.
2. **`tecp2021` missing author — FIXED** in `references.bib`: **Chekol, Melisachew Wudage**, K-CAP 2021, pp. 253–256, DOI `10.1145/3460210.3493558` (resolved via dblp; ACM DL returned HTTP 403 to direct fetch — see citation table). Renders correctly in the rebuilt PDF (`main.bbl`: "Melisachew~Wudage Chekol").
3. **Non-finite ingest guard — ENFORCED** (was "specified, not enforced", spec §0 / limitation 7). Engine v2.1:
   - `signatures_from_tensor` rejects non-finite input tensors (`ValueError`).
   - `TemporalNode.append` rejects NaN anywhere, non-finite `valid_from`, and `-inf` `valid_to`; `valid_to=+inf` (open validity, the engine's own sentinel, load-bearing for the O(log V) fast path) remains legal.
   - Open validity is now encoded as **JSON `null` in the version-anchor preimage** (previously the bare `Infinity` token — invalid RFC 8259, non-portable). Every hashed preimage is now strict JSON. `canonical_bytes`/`H` unchanged (D5 fuzz contract preserved). Concept/leaf anchors byte-identical to v2/v3; only open-validity *version* anchors changed, and a pre-change grep confirmed **no recorded artifact pins an absolute version-anchor value**.
   - Guard behavior verified by direct probe: NaN tensor → rejected; `(nan, 20)`, `(10, nan)`, `(10, -inf)`, `(inf, 20)` → rejected; `(10, inf)`, `(10, 20)` → accepted; preimage of an open-validity anchor parses as strict JSON and re-hashes to the returned anchor.
   - Also: stale `CLAIMS_EVIDENCE_MATRIX.md` SS row reconciled to the code (strip re-verified by grep: only removal-note comments remain).

## 2. Empirical battery (§2 thresholds; command + result per test)

Core suite: `PYTHONHASHSEED=0 bash verification/reproduce.sh` → `_fable5_repro.txt`. Extension: `python verification/fable5_extension.py` → `_fable5_ext.txt` (21/21 PASS). D-series re-runs → `_fable5_dseries.txt`, `_fable5_d5.txt`.

| §2 test | Threshold | Result | Where |
|---|---|---|---|
| Merge-order invariance | 1 form AND 1 CID across **N ≥ 10⁴** | **PASS** — 10,000 permutations → 1 CID; 10,000 random bracketings → same 1 CID; also 10,000 builds → 1 anchor on real full-ICEWS14 leaves | E1a/E1b; `_fable5_D1_icews_full.txt` B1 |
| −B ablation (decision gate) | must show CID instability | **PASS** — order-sensitive merge: **10,000/10,000 distinct** CIDs | E1c |
| Idempotence | bit-identical to dedup baseline | **PASS** — anchor-equal AND byte-equal canonical form | E2 |
| Gap-preservation | interval-set equality vs ground truth; 0 spurious hull-fill | **PASS** — 500/500 exact vs point-set oracle; wrong=0, spurious=0 | E3; also D4 dim3 500/500 |
| Signature determinism | identical CID, fixed seed + epoch artifact | **PASS** — persisted `.npz` epoch artifact reloaded → identical anchors/s/e/v | E4 |
| Exact source recovery (gate) | P = R = **1.0** exact | **PASS** — 200 random concepts (1–40 leaves), exact; D4: 2000/2000 | E5; D4 dim1 |
| Tamper-evidence | 100% affected-path CIDs change; detection 1.0 | **PASS** — 1000/1000, collateral=0 | E6; D4 dim4 |
| Collision over meaning | 0 collisions, non-equivalent sets | **PASS** — 0/20,000 | E7; D5 T6 |
| Dedup | 100% same-CID for identical knowledge | **PASS** — 500/500 (reorder+duplicate variants) | E8 |
| Point-in-time (valid + system time) | 100% on synthetic | **PASS** — 2000/2000 vs brute-force bitemporal oracle (mixed in-order/out-of-order logs) | E9 |
| p95 retrieve+verify (gate) | sub-second interactive | **PASS** — p95 = **0.773 ms** (p50 0.375 ms), 100-leaf concept, 1000 queries; flagship cohort p95 = 4.4 µs | E10; F6 |
| Full-scale D1 re-run (ICEWS14 full, 90,730 quads) | reproduce pinned numbers on v2.1 | **PASS** — rSVD 1.0036, faithful==global **100.0%**, hull-loss **55.3%** (mean 1.119×, max 2.779×) — byte-identical to recorded | `_fable5_D1_icews_full.txt` |
| Full-scale D1 re-run (GDELT 80k cap, 1,877,600 quads) | reproduce pinned numbers on v2.1 | **PASS** — rSVD 1.0027, faithful==global **100.0%**, hull-loss **85.6%** (mean 1.134×, max 1.627×); 9/9 probe PASS, 0 FAIL — identical to recorded to every digit (wall 2051.2 s vs recorded 988.2 s: slower session, correctness unaffected) | `_fable5_D1_gdelt.txt` |
| Core regression (slice) | byte-identical correctness lines | **PASS** — determinism gate diff clean; 14/14 probes; 6/6 property tests; mutation non-vacuous; rSVD 1.0048 / 100.0% / 58.9% unchanged | `_fable5_repro.txt` |

**All three §2 decision gates cleared:** −B shows instability (T4 demonstrated); recovery exact (Leg C exact); p95 interactive (no repositioning to offline audit needed).

## 2b. Pre-registered prediction test (YAGO11k / Wikidata12k) — **REFUTED AS STATED** (2026-07-02)

The paper's falsifiable prediction ("interval corpora should exhibit *much lower* hull-loss than the event corpora, because the penalty rises with recurring-validity density") was executed for the first time.

- **Acquisition (first, hashes now pinned):** ATiSE redistribution of the HyTE corpora, `github.com/soledad921/ATISE` @ `711e2136e10b54acbdd7a69ad7822837ce5c44c8`. Split sha256: yago train `e709ff0e…` / valid `f3a39462…` / test `cc94fd96…`; wikidata train `90b42097…` / valid `ade5b9c5…` / test `f9d6b1bb…`. Log: `_fable5_yago_wiki_fetch.txt`.
- **Adapter** (`fetch_expand_yago_wikidata.py`): year granularity; one event row per validity year; start-unknown DROP (Wikidata 1,405; YAGO 0); end-unknown → open validity clipped at corpus horizon; pre-1000 CE DROP (245 / 50); post-2020 start DROP (5 / 0 — YAGO carries noisy future end-years, max seen 2844); end<start DROP (45 / 10). YAGO11k: 20,214 facts → 437,727 rows (`yago11k_interval.tsv` `14cbcc96…`); Wikidata12k: 39,156 facts → 431,923 rows (`f79a882c…`).
- **Runs** (v2.1 engine, pinned env, uncapped): `_fable5_D1_yago11k.txt`, `_fable5_D1_wikidata12k.txt`.

| Corpus | facts | hull-loss (frequency) | mean loss | max loss | rSVD | guarantees |
|---|---|---|---|---|---|---|
| YAGO11k (interval) | 20,214 | **66.3%** | 1.028× | 1.086× | **1.0000** | all PASS |
| Wikidata12k (interval) | 31,937 | **80.1%** | 1.088× | 1.557× | **1.0000** | all PASS |
| *(event reference)* ICEWS14-full / GDELT-80k | 50,295 / 80,000 | 55.3% / 85.6% | 1.119× / 1.134× | 2.779× / 1.627× | 1.0036 / 1.0027 | all PASS |

- **Verdict: the prediction FAILS as stated** — interval-corpus hull-loss *frequency* (66–80%) sits inside the event range (55–86%), not below it.
- **Diagnosis (two-level confusion in the original mechanism):** the *frequency* of hull-loss is governed by between-fact dispersion within a relation grouping (every real corpus has it); within-fact recurrence — what interval corpora lack — governs the *magnitude*. Magnitude is indeed far lower on interval corpora (mean 1.028–1.088× vs 1.119–1.192×; max 1.09–1.56× vs up to 3.60×).
- **Side observations:** rSVD is *exact* (ratio 1.0000) on block-interval matrices; every backend-independent structural guarantee (canonicality 10⁴→1, faithful==global=100%, recovery, tamper, dedup) passes unchanged on both corpora.
- **Paper updated, not smoothed:** the Conclusion's prediction paragraph now reports the refutation and the corrected (again-falsifiable) mechanism; the D1 mechanism sentence was refined; both corpora were added to the scale table; HyTE + ATiSE citations added (HyTE verified against the ACL Anthology).

## 3. Break-tests (§3 — expected failure mode, observed exactly)

| Test | Expected | Observed | Where |
|---|---|---|---|
| μ′-swap (forged 64-hex anchor) | shape-check (I) passes; hash-check (H) fails deterministically | **exactly that** — I(tampered)=True, H(tampered)=False; C strictly finer than I | E11 |
| Reordering attack | CID invariant | 1700 adversarial constructions → 1 anchor (D5 T1); 10⁴ orders → 1 (E1) | D5 T1, E1 |
| **Poisoned-lineage excision — FIRST EXECUTION** | traced to origin; clean recompute = expected post-excision CID; **no unaffected CID changes** | **PASS on all three**: poison found in trace and mapped to origin record; post-excision CID == independently-computed clean CID == never-poisoned CID; collateral = 0 (unrelated concept + both clean subconcepts unchanged) | E12 |
| Tamper propagation | every ancestor on path re-anchors; others don't | 1000/1000; collateral 0 | E6, D5 |
| Replay/duplication | idempotent absorption, no drift; `tx`/arrival outside anchor | anchor stable after 50 replays; dicts 5→5, 6→6; same fact at tx=1 vs tx=9 → same anchor | D5 T3; D4 dim6 |
| Cold start / sparse time | honest degradation, no fabrication | `as_of` before first knowledge → None; bound stated (answers only inside recorded validity) | E13 |
| External-anchor bound (audit_tests) | bare engine does NOT catch delete/reorder/backdate | confirmed: GAPs without the hash-chained `AuditLedger`; with ledger: edit/delete/reorder/backdate all caught | `_fable5_dseries.txt` §[B]/[C] |
| Fuzzing | no crash, deterministic | 21 cases, 0 crashes, NaN-hash determinism preserved post-guard | D5 T5 |
| Z3 (D2) honest refusal | sufficiency unsat; collision assumption load-bearing; unbounded not certified | check1 unsat, check2 unsat, check3 **sat** (assumption required), check4 **sat** (induction needed) — unchanged | `_fable5_dseries.txt` |

**Poisoned Lineage Excision is now citable** (first execution, threshold met in full).

## 4. Citation review (§4 — primary source or cut)

| Item | Status | Source actually fetched |
|---|---|---|
| `li2026astrolabe` arXiv:2604.10435 | **RESOLVED — real, correctly characterized.** "Astrolabe: A Content-Addressable Hypergraph for Semantic Knowledge Management", Xinze Li, submitted 2026-04-12; SHA-256 content identity confirmed in abstract | `https://arxiv.org/abs/2604.10435` (fetched this run) |
| TRACE-KG arXiv:2604.03496 | **NOT CITED** — not in `references.bib`, not in `main.tex`; instruction item moot (nothing to verify or remove) | grep of bib/tex |
| `tecp2021` (K-CAP) | **FIXED** — author Melisachew Wudage Chekol, pp. 253–256, DOI confirmed | `https://dblp.org/search?q=…` (ACM DL direct fetch returned **HTTP 403**; dblp bibliographic record used — title/venue/year/DOI/pages all consistent with the bib DOI) |
| Claim↔label audit | **PASS** — T1→CRDTs, T2→provenance semirings/aggregation, T3→corollary of K⊗M (D3), T5→XTDB/Datomic: all carried as INHERITED in Table 1 + appendix; none presented as novel. No fabricated attributions found; nothing needed softening beyond fix #1 | `main.tex` read-through this run |

## 5. Code ↔ spec review (§5, against the REAL `CANONICAL_SERIALIZATION_SPEC.md`)

- **Primitive encoding**: `json.dumps(sort_keys=True, separators=(",",":"), ensure_ascii=False).encode("utf-8")` → SHA-256 full hex — **matches spec §1 exactly** (code read; D5 T6 re-verified `anchor == sha256(canonical_bytes)`).
- **Normal forms**: leaf `{schema,kind,src,emb}`; concept `{schema,kind,label,leaves:sorted}`; version `{schema,kind,addr,content,valid_from,valid_to}` — **match §2**; hull/intervals **not** in identity; **`tx` and arrival `d` excluded** from both anchors (code + D4 dim6 + D7).
- **Append-only**: no mutation of committed versions anywhere; no delete API; supersession/retraction are appends (D7 retraction demo). `_starts`/`_fast`/`_monotonic` are index state, not committed rows.
- **Verification idempotence**: `verify_leaf`/trace recompute and compare, never write (D5 T3: 50 replays, dict sizes stable).
- **Non-finite guard**: now enforced (fix #3). Remaining scope note (spec §5.1, unchanged): leaf-anchor float formatting is CPython-pinned; a cross-language CID claim still requires a fixed-precision decimal encoding — **stated, not hidden**.
- **DIVERGENCE (reported, not silently fixed): hash agility.** `H` hard-codes SHA-256; it is **not** parameterized. The threat model IS documented (forgery reduces to SHA-256 collision — D5 T6; external-anchor bounds — audit_tests). The paper claims no hash agility, so no paper claim is affected. **Proposed repair** (future, out of this run's scope): injectable hasher constant + `schema` version bump on migration.

## 5b. Machine-checked T4 fragment — Lean 4 proof of serialization injectivity (2026-07-02)

The upgrade path the paper named in Future Work is now executed: the non-cryptographic
serialization-injectivity fragment of T4 — the exact piece Z3 refused (D2 check4, needs unbounded
induction) — is machine-checked.

- **Artifact:** `verification/lean/T4_Injectivity.lean` (Lean 4.31.0, core only, no mathlib).
  Main results: `encode_injective` (canonical concept serialization is injective at the
  Unicode-codepoint level) and `encode_distinguishes` (distinct normal forms ⇒ distinct preimages).
  **Compile: `lean T4_Injectivity.lean` → exit 0, zero errors, zero warnings, zero `sorry`/`admit`.**
- **Model fidelity (bridge, executed):** `verification/lean/bridge_check.py` → **BRIDGE: PASS** —
  5 shared adversarial vectors identical across Lean `#eval` == line-by-line Python model ==
  CPython `json.dumps(sort_keys=True, separators=(",",":"), ensure_ascii=False)`; **20,000-case
  differential fuzz (controls, quotes, backslashes, U+2028/29, astral planes) ALL MATCH**; no
  sorry/admit in source. Log: `verification/lean/_bridge_out.txt`, `_lean_out.txt`.
- **Honest scope (stated in the paper):** proof is at codepoint level (UTF-8 injectivity on scalar
  sequences is standard, assumed); covers the CONCEPT normal form — the one T4 rests on; leaf and
  version forms (floats) remain measured-only; model↔CPython correspondence is fuzz-established,
  not a verified compilation of CPython.
- **Label discipline:** T4 overall stays **MEASURED (strong)** — the SHA-256 assumption remains and
  is not removable (Z3 check3). What changed: the distinguishing half now rests on SHA-256 **alone**;
  the injectivity fragment itself is **PROVEN (machine-checked)**. Paper updated in §4.2, Limitations
  (2), Future Work, claim table, abstract, and the Reproducibility Statement (Machine checks entry).

## 6. Flagship end-to-end (§6 — clinical 2015→2019 supersession, TKG core)

Scenario executed live (`fable5_extension.py` §F), every step from ingest (rSVD on a 12-fact × 60-month exposure tensor) to verified retrieval:

1. **Auditability** — cohort concept → 12/12 exact sources recovered, hash-verified. PASS
2. **Canonicality (live)** — 1000 ingestion orders → 1 CID (equal to the built concept's). PASS
3. **Gap-preservation** — patient with two disjoint drug courses `[0,5) ∪ [42,47)`: faithful membership at month 20 = **False** (correct); convex-hull baseline = **True** (**wrong membership**, demonstrated). PASS
4. **Time-travel** — `as_of(2016)`=drugX, `as_of(2020)`=drugY (valid-axis supersession); `as_of(2017.5, tx≤2)`=drugX vs `tx≤3`=contraindication (what-did-we-believe). PASS
5. **Tamper-evidence** — one-byte source mutation re-anchors the cohort; sibling patient concept untouched. PASS
6. **Latency** — p95 retrieve+verify = 4.4 µs (cohort), 0.773 ms (100-leaf battery concept): interactive. PASS

**Boundary (narrated verbatim in the run output, §6 requirement):** the demo proves **which sources were claimed and that the chain wasn't altered** — lineage and integrity. It does **not** prove any clinical conclusion true. **Lineage ≠ truth**; truth adjudication is a separate, external check. The legal/annotation scenario was **not run** (spec-only layer — would have been a phantom test).

## 7. Verdict summary (labels intact — a green test promotes nothing)

| Claim | Label (unchanged by this run) | This run's evidence |
|---|---|---|
| T1 order/bracketing invariance | INHERITED + MEASURED (strong) | 10⁴ perms + 10⁴ bracketings → 1; full-corpus B1 10⁴ → 1 |
| T2 exact source retention | INHERITED + MEASURED | P=R=1.0 exact (E5, D4) |
| T3 gap-preservation | COROLLARY (argued) + MEASURED | 500/500 vs oracle; hull wrong-membership demo (F3) |
| T4 B→C dependency | **MEASURED (strong) — NOT PROVEN** | −B 1 vs 10,000; Z3 check3 still sat (SHA-256 assumption load-bearing) |
| T5 bitemporal auditability | INHERITED + MEASURED | 2000/2000 oracle agreement; late-append safety (14/14 probes) |
| Poisoned-lineage excision | **MEASURED (new — first execution)** | traced + exact post-excision CID + 0 collateral (E12) |
| Compliance/sequence integrity | bounded: needs external `AuditLedger` + sealed timestamp | audit_tests GAPs re-confirmed |

## 8. Explicit list: FAILED / softened / UNVERIFIED

- **REFUTED (scientific prediction, not a system failure):** the pre-registered interval-corpora hull-loss prediction — **fails as stated** (§2b). Reported in the paper verbatim as a refutation with the corrected mechanism; all engine guarantees passed on the same runs.
- **FAILED (system):** none in this run (21/21 extension, 14/14 probes, 6/6 property, 6/6 D5, D4/D6/D7 all pass, both D1 full-scale re-runs pass, both interval-corpus runs pass structurally).
- **Softened:** the B→C claim (necessary-and-sufficient → necessary + conditionally sufficient) — fix #1, deliberate.
- **UNVERIFIED / not run (stated, not smoothed):**
  - Full uncapped GDELT (760,682 unique facts) — dense Leg-A memory ceiling stands (paper Limitation 4).
  - Cross-language CID portability of *leaf* anchors (float formatting CPython-pinned; spec §5.1).
  - ~~Unbounded serialization injectivity~~ — **CLOSED 2026-07-02** (§5b): machine-checked in Lean 4, CPython-bridged. T4 as a whole stays MEASURED (strong) — SHA-256 remains; leaf/version normal forms (floats) remain measured-only.
  - The *corrected* hull-loss mechanism (frequency vs magnitude split, §2b) — now itself a falsifiable claim, untested on further corpora.
  - Legal/annotation-layer scenario — spec-only, not built, not tested.
  - ACM DL page for `tecp2021` not directly fetched (HTTP 403); author list sourced from dblp's record of the same DOI.

**Final gate check (§0.1):** every number above maps to a command + logged output in `verification/_fable5_*.txt`. Anything not executed is in §8 and labeled UNVERIFIED.
