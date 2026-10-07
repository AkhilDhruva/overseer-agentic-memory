# Fable 5 — Fix + Clean Verification Run

**Purpose:** Apply the identified fixes, then execute a full clean re-verification — empirical battery, break-tests, citation review, code review, and the flagship end-to-end use-case run. Return a **re-verifiable evidence log**, not a narrative of success.

---

## §0 — Operating discipline (non-negotiable; read first)

1. **Execute, don't assert — your own Axiom U applies to you.** Every hash, CID, metric, and verdict must come from an executed tool run with the command and output captured. A number that appears in prose without a corresponding logged execution carries **zero evidential weight** and is treated as UNVERIFIED. You are a generator; the axiom binds you exactly as it binds any generator.
2. **Clean room.** Fresh checkout, clean virtual environment. Before running anything: purge all `__pycache__/` and `*.pyc` — a stale-bytecode incident previously produced false test symptoms; do not repeat it. Pin the numeric stack (BLAS/LAPACK versions), fix all seeds — a prior reproducibility failure traced to an unpinned BLAS backend. Persist the decomposition epoch artifact so signatures reproduce.
3. **Kill-or-confirm, not confirm.** Try to break each claim, then report what survived. A PASS is meaningful only if the matching break-test genuinely could have failed. Report failures and surprises prominently; do not smooth them.
4. **Epistemic labels stay attached.** Every claim keeps its status: PROVEN / MEASURED-strong / COROLLARY / INHERITED / CONJECTURED / REFUTED. **A passing test does not promote a claim's status.** T4/CAI is MEASURED-strong (distinguishing half rests on SHA-256 collision resistance) — a green permutation test does not make it PROVEN.
5. **Reproducibility.** Log seeds, versions, exact protocol so a third party (or the adversary agent) reruns and gets the same numbers.

## §1 — FIX (apply before any testing)

**Two label corrections from review of the [2,9,3,1] artifact. The mathematics is sound; only the labels are wrong.**

- **Theorem 2 — retitle.** "Syntactic undecidability of compliance" is incorrect. The proof establishes that compliance is *underdetermined by the artifact alone* (C is parameterized by spine state σ; two spine states disagree on the same x) — an information/parameterization result, **not** a computability one — and the M3 gate decides compliance in linear time given (x, σ), so it is provably *decidable*. Retitle to **"Compliance is underdetermined by the artifact (spine-relativity)."** Keep the proof and corollary verbatim.
- **M4 lemma — relabel COROLLARY.** The lemma (strictly-increasing `valid_from` ⇒ derived intervals half-open, pairwise non-overlapping, gap-free) is consistent with T3's prior retirement to a corollary of aggregation provenance. Label it **COROLLARY**, not a novel result surfaced by a defect repair. Do not let the "defect repair" framing re-promote gap-preservation to a fresh contribution — that reopens the overclaim T3's retirement closed.

**Confirmed correct — do NOT change** (fixing correct work risks breaking it): Theorem 1 (C ⊊ I; μ′-swap witness needs only functionality of SHA-256), Theorem 3 (correctly conditioned on collision resistance), Axiom U, Defect 1 repair (`TKG:BODY` delimiter), upgrades M2/M3/M5.

**Paper-side fix (only if this run is in scope for the paper):** abstract + contribution paragraph must read **"load-bearing / operationally necessary in the tested architecture,"** not "necessary and sufficient" — §4.2 supports only necessity; the distinguishing direction is conditional on SHA-256. Align to settled naming: **Canonical Identity Theorem (T4)** establishing **Canonical Address Invariance (CAI)**, scoped to assembly order and grouping (not synchronization/agent order).

## §2 — CLEAN TEST RUN (empirical battery, from the §0 clean room)

Re-run each with its threshold. Mark PASS/FAIL, attach the execution log.

| Test | Pass threshold |
|---|---|
| Merge-order invariance | 1 canonical form AND 1 CID across **N ≥ 10⁴** random permutations/bracketings (earlier ablation used 2,000; clean-run target is 10⁴) |
| Idempotence (duplicate facts) | bit-identical to dedup baseline |
| Gap-preservation | interval-set equality vs ground-truth union; **0** spurious hull-filling |
| Signature determinism | identical CID given fixed seed + fixed epoch artifact |
| Exact source recovery | Precision = Recall = **1.0** (exact, not approximate) |
| Tamper-evidence | 100% of affected-path CIDs change; detection = 1.0 |
| Collision over meaning | **0** collisions for non-equivalent source sets |
| Dedup | 100% same-CID for semantically identical canonical forms |
| Point-in-time (valid + system time) | 100% on synthetic |
| p95 retrieval+verify latency | sub-second (interactive) |

**Decision gates (Part 10 — stop conditions):** if the **−B ablation** does NOT show CID instability, T4 is not demonstrated → stop, fix the canonical serialization spec. If exact-source-recovery ≠ 1.0, Leg C is not exact → fix before any claim. If p95 is not interactive → reposition as offline audit.

## §3 — BREAK-TEST (adversarial / negative — try to make it fail)

For each: state the expected failure mode, confirm the system exhibits exactly it (no more, no less).

- **μ′-swap (Thm 1 witness):** replace a declared hash with any other 64-hex value → H fails deterministically; I still passes (shape unchanged). Confirms C ⊊ I.
- **Reordering attack:** worst-case ingestion orders → CID invariant (the §2 merge test, run adversarially).
- **Poisoning + `recompose_filtered`:** inject a false source, then excise it. **This excision test has NOT been run before — this is its first execution, not a re-run.** Threshold: the bad source is traced to origin, clean recompute yields the expected post-excision CID, and **no unaffected node's CID changes**. This is the "Poisoned Lineage Excision" result — citable *only* once it passes with this threshold.
- **Tamper propagation:** mutate one source byte → every ancestor CID on the path changes; unaffected paths do not.
- **Replay/duplication:** re-send identical episodes → idempotent absorption, no state drift (confirms `ingested_at` is outside the content anchor).
- **Cold-start / sparse time:** unseen time slices → document degradation honestly; state the interpolation-only bound rather than hiding it.

## §4 — CITATION REVIEW (heavy — citation-hallucination history applies)

- **Verify Tier-3 against primary source, not memory:** Astrolabe (reported arXiv:2604.10435) and TRACE-KG (reported arXiv:2604.03496). Confirm existence, authors, claims directly on arXiv. If either does not resolve, **REMOVE it** and fall back to Merkle-CRDTs/IPLD as nearest neighbor — do not let a possibly-nonexistent paper anchor "closest competitor." Report each item's resolved status with the URL actually fetched.
- **Fix the malformed K-CAP reference** (missing authors) against the primary source.
- **Claim↔label audit:** for every citation, confirm the surrounding claim's status label matches what the source actually supports. Flag any INHERITED result cited as if novel (CRDTs/T1, aggregation provenance/T2, mereology as T4's ancestor).
- **No fabricated attributions.** If a claim can't be sourced, cut or soften — never invent a citation. Report anything softened.

## §5 — CODE REVIEW

- **Canonical serialization is make-or-break:** confirm the implemented normal form matches the spec exactly (field order, NFC, U+001F separators, delimiter boundary), and that `ingested_at` / mutable header metadata are excluded from the preimage (Thm 3.ii / Defect 1).
- **Append-only integrity:** no committed row is ever mutated — `valid_to` is derived (M4), supersession writes a new version, retraction is a compensating tombstone append, never a delete.
- **Gate determinism:** V(x, σ) deterministic and idempotent on committed rows (re-verification recomputes 1–6, never re-appends).
- **Hash agility:** hash parameterized, threat model documented.
- Report any spec/implementation divergence as a defect with a proposed repair — same discipline as the two already fixed.

## §6 — PERFECT USE-CASE RUN (the flagship end-to-end — the priority)

One clean end-to-end scenario exercising every property at once, ingest → verified retrieval. Pick the scenario hitting the most properties. Candidates: clinical 2015→2019 supersession (TKG core) or legal citation-attribution chain (annotation layer, if built). **Specify which; if unset, default to the clinical/TKG-core scenario, since the annotation layer is spec-only.** Each step returns a captured artifact:

1. **Auditability** — from a top-level concept, recover exact sources, hash-verified.
2. **Canonicality** — same facts ingested in many orders → identical CID (live).
3. **Gap-preservation** — a disjoint/recurring-validity query returns correct membership where a hull-collapsing baseline returns *wrong* membership.
4. **Time-travel** — "what did we believe as of date X" vs "what is true now."
5. **Tamper-evidence** — mutate a source → ancestor CIDs change → detection.
6. **Latency** — p95 sub-second on retrieve+verify.

**Boundary that MUST hold in the demo (especially the legal one):** the system proves **lineage and integrity** — which sources were claimed, and that the chain wasn't altered — **NOT** that the conclusion is correct. Do not narrate it as "caught the false claim" or "proved the label true." It proves the record; a separate check judges truth. **Lineage ≠ truth.**

## §7 — REPORT FORMAT (what to return)

A single evidence log Aki (or the adversary agent) can independently rerun:
- **Environment block:** checkout hash, package + BLAS versions, seeds, epoch-artifact hash.
- **Per-test:** command run, raw output excerpt, PASS/FAIL vs threshold.
- **Fix confirmation:** the two labels corrected, diff shown.
- **Citation table:** each flagged item, resolved status, URL fetched.
- **Verdict summary** with status labels intact — and an explicit list of anything that FAILED, was softened, or remains UNVERIFIED.

**Final gate:** nothing is reported as "verified" that wasn't executed (§0.1). If a claim can't be backed by a logged run, it stays UNVERIFIED and says so.
