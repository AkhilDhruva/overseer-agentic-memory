# Fable 5 Verification — Independent Review, Findings, and Corrected Start-to-End Protocol

*Reviewer pass over `Fable5_Verification_Run_Instructions.md`, grounded in the artifact actually on disk (engine `tkg_spine_v2.py` sha256 `40361e42…`, `main.tex`, `verification/`, `CANONICAL_SERIALIZATION_SPEC.md`). Every claim below was executed or read, not assumed.*

---

## VERDICT (one line)

The instructions are **methodologically excellent but aimed at a different artifact than the one on disk.** Reconcile the two *first*; then most of the run is already satisfied by `verification/reproduce.sh` and the `verification/` campaign — Fable 5 should **extend and re-execute**, not re-derive, and must **not chase the phantom items** the instructions inherited from an earlier/aspirational design line.

---

## PART A — What the instructions get right (keep, verbatim)

- **§0.1 Execute-don't-assert.** A number without a logged run = UNVERIFIED. Correct and non-negotiable.
- **§0.2 Clean room** (purge `.pyc`, compile-gate, pin BLAS, fix seeds). This is exactly the lesson from the Jun-28 stale-bytecode "green" incident and is already institutionalised in `reproduce.sh`.
- **§0.3 Kill-or-confirm** — a PASS only counts if the matching break-test could have failed.
- **§0.4 Epistemic labels don't get promoted by a passing test** (T4 stays MEASURED-strong).
- **§6 boundary: Lineage ≠ truth.** The system proves *which sources were claimed and that the chain wasn't altered*, NOT that the conclusion is correct. This must survive into the demo narration verbatim.
- **§3 Poisoned-lineage excision** treated as a *first execution*, not a re-run.
- **§4 Primary-source-or-cut** citation discipline.

Keep all of the above. The problems are in *what* it points these good habits at.

---

## PART B — CRITICAL: instructions ↔ artifact drift (BLOCKER — reconcile before any run)

An independent verifier following the instructions verbatim would **verify claims and files that do not exist** in the artifact, and **miss the claims that do.** Executed/read evidence:

| Instruction assumes | On disk (verified) | Action |
|---|---|---|
| **"Axiom U"** as a named object (§0.1/§0.4) | No string "Axiom U" / "Axiom" / `\newtheorem` anywhere in `main.tex` | Drop the name; restate as "the campaign's execute-don't-assert discipline + `CONSOLIDATED_STATUS` labels." |
| Named **Theorem 1 (C⊊I), Theorem 2, Theorem 3**, **"T4/CAI"** | `main.tex` has an **informal T1–T5 property table**, no `\begin{theorem}` envs, no "CAI" token | Point every check at the **T1–T5 table + its status labels**, not at theorem numbers. |
| §1 fix: retitle Thm 2 **"syntactic undecidability of compliance"** → "underdetermined…" | **Neither phrase exists** in `main.tex`; "undecidab*" absent entirely | **Phantom fix — delete it.** T2 is "composed value retains its exact source set." |
| §1 fix: relabel **M4 lemma** COROLLARY | No "M4 lemma"; gap-preservation (T3) **already adjudicated COROLLARY** in `D3_t3_independence.md` | Phantom — the real T3 label is already done. |
| §5: canonical form uses **`TKG:BODY` delimiter, U+001F separators, NFC** | Engine + `CANONICAL_SERIALIZATION_SPEC.md` use **plain JSON**: `json.dumps(sort_keys=True, separators=(",",":"))`. `grep TKG:BODY = 0`, `U+001F = 0`, no NFC | **§5 checklist is wrong.** Verify against the *real* JSON spec (below). |
| §4: verify/remove **TRACE-KG (arXiv:2604.03496)** | Real paper ("Beyond Predefined Schemas: TRACE-KG…") but **NOT in `references.bib`, NOT cited** in `main.tex` | Nothing to verify or remove; note the instruction points at an absent citation. |
| **Compliance gate `V(x,σ)`, spine state σ, `recompose_filtered`, `[2,9,3,1]` artifact, annotation/legal layer** | Not in the built engine; `CONSOLIDATED_STATUS` says the **annotation layer is "spec-only."** Clinical/TKG-core is the only built scenario | Default §6 to the **clinical supersession** scenario; mark the legal/annotation demo **hypothetical**, do not test a gate that isn't built. |
| §1 paper-side fix: **"necessary and sufficient" → "load-bearing/necessary"** | **STILL LIVE** in the abstract AND intro of `main.tex`, and in `CONSOLIDATED_STATUS §1` | **This is the ONE real §1 fix. Apply it** (see Part C.3). |

**Gate:** update the instructions to the T1–T5 reality before Fable 5 executes, or the run produces confident PASS/FAIL verdicts about things that aren't there.

---

## PART C — My independent findings (executed; with evidence)

**1. Persisted-artifact check — PASS.** `sha256sum tkg_spine_v2.py` = `40361e42b8dee212…` = the recorded canonical; `py_compile` OK; `Version` has `tx` (bitemporal). The 260-line truncated build is quarantined as `tkg_spine_v2.py.truncated_bak` (sha `59095829`, does **not** compile). So the file that must be verified *is* the file on disk. Good — but Fable 5 must re-assert this every run (the Jun-28 incident was exactly a divergence between working copy and persisted file).

**2. Citations audited against `references.bib`:**
- `li2026astrolabe` → **arXiv:2604.10435, Li, Xinze — real, correctly characterised** (content-addressable hypergraph, excludes refs from hash, no composition/temporal). ✅
- **TRACE-KG (2604.03496)** — resolves to a real title, but is **not in the bib and not cited.** The §4 instruction about it is moot. (If you *intend* to cite it as a nearest-neighbour, add it; otherwise ignore.)
- `tecp2021` (K-CAP TeCP) — **MISSING `author=` field. Confirmed defect.** DOI `10.1145/3460210.3493558`. The model is "TeCP (Temporal Candecomp/Parafac)"; a web search did **not** expose the author list, so **do not guess** — pull the authors from the ACM DL page and fill the field. Until then label the reference **UNVERIFIED-author**, not done.
- The earlier precision fix is in place: `gambette2007` (recognition NP-completeness) and `vanbevern2014` (2-union independent-set selection hardness) are distinct entries — keep selection-hardness citations pointed at `vanbevern2014`.

**3. B→C overclaim is STILL LIVE (the real, important fix).** `main.tex` abstract: *"a provably canonical composition is the necessary and sufficient condition for content-addressing derived summaries"*; intro repeats *"necessary and sufficient."* This contradicts (a) the −B ablation, which only demonstrates **necessity** (1 canonical vs 2000 addresses without B), (b) the honest label **T4 = MEASURED (strong), not PROVEN**, and (c) the Z3 D2 result that the *distinguishing* (sufficiency) half is **conditional on SHA-256 collision-resistance**. `CONSOLIDATED_STATUS §1` carries the same overclaim. **Fix everywhere to:** *"canonical composition is **necessary** for a stable de-duplicating summary address (shown by the −B ablation) and **sufficient by construction, modulo SHA-256 collision-resistance** (the distinguishing half)."* This was already flagged by a prior positioning guardrail — it just never landed in the prose.

**4. Doc-vs-state lag (minor).** Self-similarity is **genuinely removed from the code** (`run_on_tkg.py` retains only the removal-note comments; verified by grep), consistent with the honest real-data negative (CR_fine ≈ 1 on ICEWS). But `CLAIMS_EVIDENCE_MATRIX.md` still says SS is "still present ~lines 202–221." Reconcile the matrix to the code.

**5. NaN/finite ingest guard — confirmed ABSENT** (`grep isfinite|allow_nan tkg_spine_v2.py` empty). Spec §0 already flags it as "specified, not enforced." Until the one-line guard exists, the *portable cross-implementation* CID claim has a real hole: `json.dumps` emits bare `NaN`/`Infinity` (invalid JSON), so a conforming reader on another stack rejects the byte stream. Enforce or keep it explicitly scoped to CPython.

**6. Obsolete-number watch.** My own earlier-session hull-loss figures (65.1% / 74.9%) were **correctly dropped** (produced on an unpinned backend). Canonical is now the **backend-pinned range 55.3–85.6%** with the hard structural number **faithful == global = 100% (exact)**. Fable 5 must **reject any resurfaced bare/unpinned %** and report hull-loss only as the pinned range.

**7. The existing `verification/` framework already satisfies most of §0/§2/§3/§5.** `reproduce.sh` does the clean room + compile-gate + `tx` assertion + determinism diff; Z3 machine-check (D2) is done and *honestly refused to certify* the unbounded case; full-scale runs exist (ICEWS14 90,730; GDELT 80k cap); data is commit-pinned + hash-verified with a CC BY-NC-SA **non-commercial** boundary noted. **Fable 5 extends, not duplicates.**

---

## PART D — Corrected start-to-end protocol (what Fable 5 actually executes)

**Phase 0 — Identity & clean room.**
`PYTHONHASHSEED=0 bash verification/reproduce.sh` (already: purge `.pyc`, compile-gate, assert `Version.tx`, determinism diff). **Add:** assert engine `sha256 == 40361e42b8dee212…`; rebuild `main.pdf` from the pinned `main.tex` (`latexmk`) and confirm it matches the shipped PDF; checksum the shipped `.docx` and confirm it is **not** `TKG_Spine_White_Paper.CORRUPT-postD3.docx`.

**Phase 1 — Reconcile (Part B).** Rewrite the instruction file to the T1–T5 reality; delete phantom §1 fixes; keep the one real one. **Gate: no PASS/FAIL for a claim or file not in the artifact.**

**Phase 2 — Empirical battery.** Run the suite; check **every** number against `EXPECTED_NUMBERS.md` + `CONSOLIDATED_STATUS` pinned ranges. Corrections to thresholds: **raise merge-order invariance to N ≥ 10⁴** (recorded runs are 5000/2000 — below the instructions' own stated 10⁴ target); assert **faithful==global = 100%** (hard); treat **hull-loss only as the pinned range**; **record an actual p95** for retrieve+verify (only point latencies 8.8 µs / 69 µs / 3.9 ms exist today).

**Phase 3 — Break-tests.** `d5_adversarial_battery.py` covers μ′-swap, reorder, tamper-propagation, replay, cold-start — run and confirm each exhibits *exactly* its expected failure mode. **First execution with threshold:** poisoned-lineage excision (bad source traced + excised; post-excision CID exact; **zero** collateral CID change). **Add the external-anchor tests** from `audit_tests.py`: edit/delete/reorder/backdate are caught **only** by the hash-chained `AuditLedger`; the bare engine does **not** commit history length — state that bound, don't paper over it.

**Phase 4 — Citations (primary source).** Fill `tecp2021` authors from ACM DL; confirm `li2026astrolabe` = 2604.10435; note TRACE-KG uncited; confirm every INHERITED citation (CRDT→T1, provenance-semiring→T2, aggregation-provenance→T3, XTDB/Datomic→T5) is labelled inherited, never novel.

**Phase 5 — Code ↔ spec.** Verify against the **real** `CANONICAL_SERIALIZATION_SPEC.md`: JSON `sort_keys=True, separators=(",",":")`; **`tx` and arrival index `d` EXCLUDED** from both concept and version anchors (same fact learned at tx=1 vs tx=3 → identical CID); hull/intervals **not** in identity. **Not** TKG:BODY/U+001F/NFC. Confirm append-only (valid_to derived; supersession = new version; retraction = tombstone append, never delete). Flag/enforce the NaN guard.

**Phase 6 — Claim ↔ label audit.** Every claim in `main.tex` must carry its `CONSOLIDATED_STATUS` label. **Kill "necessary and sufficient"** (Part C.3). T4 = MEASURED(strong) not PROVEN; T3 = COROLLARY; compliance needs the external ledger + sealed timestamp.

**Phase 7 — Flagship end-to-end.** Clinical 2015→2019 supersession (TKG core, built). Exercise: auditability (exact hash-verified source recovery) → canonicality (many ingest orders → 1 CID, live) → gap-preservation (a recurring-validity query where a hull baseline returns *wrong* membership) → time-travel (as_of belief vs now) → tamper-evidence → latency. **Narrate lineage ≠ truth.** The legal/annotation scenario is **spec-only** — mark hypothetical or skip.

**Phase 8 — Evidence log.** Environment block (engine sha256, numpy/scipy-openblas versions, `PYTHONHASHSEED`, `OPENBLAS_NUM_THREADS=1`, seeds); per-test command + raw output excerpt + PASS/FAIL vs threshold; citation table with the URL actually fetched; and an **explicit list of everything UNVERIFIED / FAILED / softened.** Final gate: instructions reconciled to artifact; nothing "verified" without a logged run.

---

## PART E — Three artifact fixes to make with the run (not just test around)

1. **Kill the "necessary and sufficient" overclaim** in `main.tex` abstract + intro and `CONSOLIDATED_STATUS §1` → "necessary (ablation) + sufficient by construction, modulo SHA-256."
2. **`tecp2021` authors** from the ACM DL primary source (do not fabricate).
3. **NaN/finite ingest guard** (one line in `signatures_from_tensor` / `Version`) + reconcile the stale SS line in `CLAIMS_EVIDENCE_MATRIX.md`.

---

## What NOT to do (so Fable 5 doesn't manufacture false work)

Do not verify, fix, or report on: **Axiom U**, **`\begin{theorem}` blocks / "CAI" token**, **"syntactic undecidability"**, the **M4 lemma**, the **`TKG:BODY`/U+001F/NFC** serialization, the **compliance gate `V(x,σ)` / `recompose_filtered` / `[2,9,3,1]`**, or the **legal/annotation layer** — none are in the built artifact. Reporting PASS/FAIL on any of them would itself violate §0.1.
