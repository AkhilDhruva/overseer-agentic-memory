# D5 — Adversarial & Robustness Battery (artifact v2 `3a8bfc50`)

**Engine under test:** `tkg_spine_v2.py`
**Engine SHA-256:** `40361e42b8dee2120561406dc16bbefa2a1772c655e606b7b3b440c266c2f0bf`
**Battery:** `verification/d5_adversarial_battery.py`
**Battery SHA-256:** `64b18a7e6c433353053e0faeeeb60028969e236fdec4ea20b3c07f7a44ecf5a6`
**Run:** `PYTHONHASHSEED=0 PYTHONPATH="<project root>" python verification/d5_adversarial_battery.py`
**Result:** `6/6 PASS`, exit 0. **Deterministic:** two consecutive runs are **byte-identical** (`diff verification/_d5_run1.txt verification/_d5_run2.txt` → empty).

Verification-by-execution: every PASS/REFUTED below is the printed output of code that was actually run against the engine's public API
(`SCHEMA, H, Signature, Concept, FractalGraph, compose, leaf_concept, TemporalNode, randomized_svd, signatures_from_tensor`).
Adversarial-but-calibrated: one initial REFUTED (T2) was traced to a **probe bug** (comparing concept Merkle-anchors against a leaf-anchor list), corrected, and re-run to PASS — recorded here in full because a false alarm is treated as a failure. No engine defect was found.

| # | Attack | Verdict | Reproducible evidence (printed) |
|---|--------|---------|----------------------------------|
| T1 | Reordering | **PASS** | 1700 orders/bracketings → **1** distinct anchor; baseline matches |
| T2 | Poisoning | **PASS** | poison traceable; removal re-anchors; good intact; unrelated untouched |
| T3 | Replay/duplication | **PASS** | anchor stable over 50 replays; idempotent union; no dict growth |
| T4 | Schema drift | **PASS** | novel label composes; mixed compose ok; pre-existing anchor unchanged |
| T5 | Fuzzing | **PASS** | 21 odd-input cases, 0 crashes, 0 nondeterminism |
| T6 | Collision / forgery | **PASS** | anchor == sha256(canonical_bytes); 0 engine collisions / 20000; reduces to SHA-256 |

---

## T1 — Reordering attack → CID invariant. **PASS**
**Threat.** Feed the same leaf set in worst-case and random orders; the content ID (concept `anchor`) must not move.
**Method.** 12 leaves from the Leg-A tensor path. Tested orders: identity, full reverse, sorted-by-anchor, reverse-sorted, **all 12 rotations**, **1500 random permutations**, plus **200 random nested left-folds** (bracketing variation) → 1700 constructions total.
**Result.** `1700 orders/bracketings -> 1 distinct anchor(s); baseline matches=True`.
**Why.** `compose` is set-union over `frozenset` leaf anchors and `Concept.anchor = H({... "leaves": sorted(self.leaves)})`; canonical sort makes the hashed bytes independent of arrival order and of bracketing (free join-semilattice: commutative + associative + idempotent).

## T2 — Poisoning → traceable + auditable removal. **PASS**
**Threat.** Inject a contradictory/false fact; it must remain (a) traceable via `trace()` and (b) removable along an auditable path where removing the leaf re-anchors ancestors and leaves unrelated nodes untouched.
**Method.** 6 clean leaves + 1 injected `FALSE_FACT` leaf (`v=666.0`, `s,e=0,99`) clustered into a root. Then rebuild the root without the poison.
**Result.** `poison_in_trace=True; remove_reanchors=True; poison_gone_after_remove=True; good_intact=True; unrelated_untouched=True`.
 - `trace(root)` lists the exact leaf-anchor set, so the false fact is **exactly localizable** (not buried in a hull).
 - Dropping the poison leaf and recomposing yields a **different** root anchor (`remove_reanchors`), the clean root contains **all** good leaf anchors and **not** the poison, and an unrelated sibling concept's anchor is **byte-identical** before/after (tamper-propagation is meaning-scoped, not global).
**Calibration note (false alarm caught).** The first run printed `good_intact=False` → REFUTED. Root cause was a **probe bug**: it checked `leaf_concept.anchor` (a 64-hex Merkle hash of the singleton leaf-set) for membership in `trace()`, which returns **leaf-set members** (the `Signature.anchor` values), not concept hashes. Verified directly: for one leaf, `gl.anchor in trace = False` but `member in trace = True`. The probe was corrected to test leaf-set membership and now PASSes. The engine was correct throughout. (Same false-alarm class as the previously-corrected P5 probe in `01_code_behavior_audit.md`.)

## T3 — Replay/duplication → idempotent, no state drift. **PASS**
**Threat.** Re-send identical facts; absorption must be idempotent with no anchor/state drift.
**Method.** Build a 5-leaf root; replay all 5 `add_leaf` calls + recompose the root **50×**; also `compose(root, root, root)` and `compose(*leaves, leaves[0], leaves[0], leaves[0])`.
**Result.** `anchor_stable_after_50_replays=True; self_join==root=True; union_idempotent=True; sig_dict 5->5; concept_dict 6->6`.
**Why.** `add_leaf` keys `sig` by content `anchor` (same content → same key, overwrite-with-identical); `compose` is set-union (`x ∪ x = x`), so duplicates are absorbed and neither the signature dict nor the concept dict grows. `tx`/arrival index are excluded from the content anchor, so re-ingesting the same world-fact yields the same address.

## T4 — Schema drift → new types compose; no global re-index. **PASS**
**Threat.** Introduce a brand-new relation/label type; `compose`/`anchor` must still work with no global re-index.
**Method.** Build an `established` concept with label `relation:knownType`; record its anchor. Then introduce a never-seen label `relation:BRAND_NEW_TYPE_é你好` (unicode), compose it, mix it with the established concept, and re-derive the established anchor.
**Result.** `novel_label_composes=True; mixed_compose_ok=True; preexisting_anchor_unchanged=True; new_label_additive=True`.
**Why.** There is **no schema registry / enum** to migrate — `label` is a free string carried into the canonical dict and the hash. A new label is just new content; existing anchors are content-derived and therefore **byte-stable** under the addition (no O(N) re-index). A new label on the same leaves produces a distinct anchor, confirming labels are first-class/additive.

## T5 — Fuzzing the serialization/anchor path → no crash, deterministic. **PASS**
**Threat.** Feed odd inputs to the canonicalization/anchor path; expect no crash and deterministic anchors.
**Cases (21).** empty leaf-set concept; `compose()` of nothing; labels with **NUL/`\x01`/`\x07` control chars**, RTL override `‮`, emoji 😀, tab/newline/CR whitespace, embedded JSON metacharacters, accented `üñîçøde`, raw `{}[],:"'`; **unicode leaf anchors** (`你好`, 💩, `é`); a **50,000-element** leaf-set; **duplicate anchors** (`compose(x,x,x)`); and **weird floats** in `Signature` (`±inf`, `0.0`, `-0.0`, `1e308`, `-1e-308`, large mantissa) pushed through both the leaf-anchor and version-anchor `H(...)` paths.
**Result.** `cases=21; crashes=[]; nondeterministic=[]; dup_dedup_to_1=True; empty_reproducible=True; huge_reproducible=True; nan_deterministic=True`.
 - Empty concept anchor (stable): `4f3c5e9c256795763cae29acbb455a46022a8fe92c5641b1abad65c7c1373f52`.
 - Duplicate anchors collapse to a 1-element leaf-set (`frozenset` + set-union dedup).
 - 50k-set anchor is reproducible across independent reconstructions.
**Documented edge (not a crash).** `NaN` floats: `canonical_bytes` uses `json.dumps` with default `allow_nan=True`, which emits the literal token `NaN` (technically non-strict JSON). It is **deterministic** (`H(... NaN ...)` repeats byte-for-byte), so anchors remain stable — but a NaN in a signature/version would serialize to a non-RFC-8259 token. This is benign for determinism; flagged for spec-completeness only.

## T6 — Collision attempt → forgery reduces to SHA-256. **PASS**
**Threat model & hash assumption.** The integrity guarantee is a Merkle/content-address construction: `H(obj) = sha256(canonical_bytes(obj))`, where `canonical_bytes = json.dumps(sort_keys=True, separators=(",",":"), ensure_ascii=False)`. **Assumption: SHA-256 is collision- and (second-)preimage-resistant.** We do **not** attempt to break SHA-256; we show forgery has **no engine-side shortcut** and therefore reduces to breaking SHA-256.
**Argument & checks.**
 1. `anchor` is **exactly** `sha256(canonical_bytes(...))` — no truncation/shortcut. Verified: `Concept({"x","y","z"}, "L").anchor == d384369de059c949f5d95f65ab69f58cd9c05220671f66e39505d78c46bc88aa`, equal to a hand-computed `hashlib.sha256` over the canonical bytes (`reduces_to_sha256=True`).
 2. **Canonical encoder is injective** over the fields we rely on: distinct `(label, sorted-leaves)` tuples produce distinct canonical byte-strings (`canonical_encoder_injective=True`). So two *different* concepts can only share an anchor via a SHA-256 collision.
 3. **No accidental engine collision**: 20,000 distinct concepts (varying leaf-sets and labels) → 20,000 distinct anchors (`no_engine_collision_over_20000=True`).
 4. **Tamper sensitivity**: altering a single leaf (`leafB` → `leafB!`) flips the anchor (`tamper_flips_anchor=True`).
**Conclusion.** To present a tampered or different leaf-set under a target anchor, an attacker must find `obj' ≠ obj` with `sha256(canonical_bytes(obj')) = sha256(canonical_bytes(obj))` — a SHA-256 (second-)preimage/collision. Under the stated assumption, provenance forgery is **infeasible**. **PASS** (within threat model).

---

## Reproduction
```
cd "<project root>"
PYTHONHASHSEED=0 PYTHONPATH="<project root>" python verification/d5_adversarial_battery.py
# 6/6 PASS, exit 0
# determinism: run twice, diff is empty
```

## Verdict
**6/6 PASS.** No engine defect found by the D5 battery. The one initial REFUTED (T2) was a probe-side comparison bug (concept-anchor vs leaf-member), corrected; the engine's poisoning/removal behavior is correct. The only spec-level note is NaN-float serialization emitting a non-strict-JSON `NaN` token (deterministic, benign for anchoring). All anchoring is content-derived, order/bracketing-invariant, idempotent under replay, additive under schema drift, robust to unicode/empty/huge/duplicate/weird-float fuzz inputs, and forgery-resistant by reduction to SHA-256.
