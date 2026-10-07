# Canonical Serialization Spec (the normal form that gets hashed)

**Keystone for T4 and for reproducible CIDs.** Derived from `tkg_spine_v2.py` (`canonical_bytes`, `H`, `Concept.anchor`, `signatures_from_tensor`) and validated against an independent, paper-derived equivalence oracle (below) — not only against the code, to avoid the tautology trap.

## 0. Domain contract (what may be hashed)
- **Strings** are UTF-8. **Integers** are exact. **Floats MUST be finite.**
- **Non-finite floats (`NaN`, `+Infinity`, `-Infinity`) are FORBIDDEN in canonical input and MUST be rejected at ingest.** Rationale: `json.dumps` runs with `allow_nan=True` by default and emits the bare tokens `NaN` / `Infinity` / `-Infinity`, which are **invalid JSON** (RFC 8259) and non-portable — a conforming reader on another stack rejects them, so the CID is not reproducible cross-implementation (found in D5 fuzzing). The encoding *is* deterministic within CPython (so it does not break integrity on this stack), but it violates the portable-canonical-form contract that T4's distinguishing property leans on.
  - **Required guard (ingest):** reject any `Signature` (`s,e,v`, `emb`), `Concept` interval, or `Version` (`valid_from`,`valid_to`) carrying a non-finite float — e.g. `if not math.isfinite(x): raise ValueError`. *(Status: **ENFORCED in engine v2.1** (sha256 `2bd6c2a3…`, 2026-07-02): `signatures_from_tensor` rejects non-finite input tensors; `TemporalNode.append` rejects NaN anywhere, non-finite `valid_from`, and `-inf` `valid_to`.)*
  - **Alternative (only if non-finite values are ever semantically required):** serialize with `allow_nan=False` and define explicit sentinel encodings — rejection is preferred. **The one semantically-required case is open validity (`valid_to = +inf`, the engine's own sentinel, load-bearing for the O(log V) fast path): v2.1 keeps `+inf` at runtime and encodes it as JSON `null` in the version-anchor preimage**, which is unambiguous (a real `valid_to` is always a finite number) and makes every hashed preimage strict RFC 8259 JSON. `canonical_bytes`/`H` themselves are unchanged (the D5 fuzz contract — raw non-finite floats hash deterministically, CPython-scoped — still holds).

## 1. Primitive encoding
```
canonical_bytes(obj) = json.dumps(obj, sort_keys=True, separators=(",",":"), ensure_ascii=False).encode("utf-8")
H(obj)               = SHA-256( canonical_bytes(obj) ).hexdigest()      # full 64 hex chars
```
- **Object keys**: emitted in ascending Unicode order (`sort_keys=True`).
- **No incidental whitespace**: `separators=(",",":")`.
- **Encoding**: UTF-8, non-ASCII passed through (`ensure_ascii=False`); the byte stream is what is hashed.
- **Hash**: SHA-256, full hex digest. (Note: `fractal_backbone.py` truncates to 16 hex — that module is NOT the paper's engine; the Spine uses the full digest.)

## 2. The three hashed object shapes (exact key sets)
| Object | Normal form (object hashed) |
|---|---|
| **Leaf** (decomposition signature) | `{"schema":"TKG-Spine-v2","kind":"leaf","src":<source-id str>,"emb":[<embedding row, each round(x,4)>]}` |
| **Concept** (composed summary) | `{"schema":"TKG-Spine-v2","kind":"concept","label":<str>,"leaves":<ASCENDING-sorted list of leaf-anchor hex>}` |
| **Version** (temporal, v2 bitemporal) | `{"schema":"TKG-Spine-v2","kind":"version","addr":[a,b,c],"content":<str>,"valid_from":<float>,"valid_to":<finite float, or null for open validity (runtime +inf; v2.1)>}` — **transaction-time `tx` and arrival index `d` are EXCLUDED** |

**The concept normal form is the one T4 rests on.** Its identity is exactly `(label, set-of-leaf-anchors)`: the leaves are de-duplicated (set) and ascending-sorted, so assembly order, bracketing, and duplicate insertion cannot change the bytes. The convex-hull `summary` and the temporal intervals are **not** in the concept normal form — they are derived views, never hashed into identity.

**Transaction/ingestion time is NON-ADDRESSING (v2).** Neither the concept anchor nor the version anchor includes `tx` (transaction time) or the arrival index `d`. This is required: two agents that learn the *same* world-fact at different moments must produce the *same* content address, or de-duplication and the B→C dependency (−B ablation) silently break. Verified: `(content, valid interval)` learned at tx=1 vs tx=3 → identical anchor. (This mirrors Astrolabe excluding its reference list from its hash — here we exclude *when we learned it* from *what is known*.) Transaction time is recorded only for audit and the bitemporal `as_of(valid_t, tx_t)` query.

## 3. Equivalence relation the spec MUST honor (paper semantics, the ground truth)
Two composed concepts denote **the same knowledge ⇔ same `label` AND same set of leaf source-anchors.** Assembly order / bracketing / duplicate facts are irrelevant. Different label, or any difference in the source set, denotes different knowledge.

→ same knowledge **must** share a CID; different knowledge **must not** (modulo SHA-256 collision resistance).

## 4. Independent equivalence oracle (validates the spec means the right thing)
See `verification/equivalence_oracle.md`. Each case is derived from the paper's semantics (§3 above), not from the code, then checked against BOTH the implementation and this spec. All cases pass (Phase 1 probes + Phase 2 property tests):
| Case | Paper says | Result |
|---|---|---|
| same leaves, 2000 different ingestion orders | same CID | 1 distinct CID ✅ |
| same leaves with duplicates added | same CID | idempotent ✅ |
| flat vs deeply-nested bracketing | same CID | identical ✅ |
| one source fact changed | different CID | changes ✅ |
| same leaves, different label | different CID | changes ✅ |

## 5. Known spec-hardening risks (honest; for a portable cross-implementation CID)
1. **Float formatting in the LEAF normal form.** `emb` (rounded 4 dp) and the energy `v` (rounded 6 dp) are floats; `json.dumps` float repr can differ across language runtimes. Rounding makes this robust in CPython but is **not** a language-independent canonical float encoding. *Concept* CIDs are unaffected (no floats), but a portable *leaf* CID needs a pinned decimal encoding (e.g., fixed-width string). **Recommend:** specify leaf float fields as fixed-precision decimal strings before any cross-stack reproducibility claim.
2. **Integer vs float `[S,E)`** are not in the concept normal form, so they don't affect concept identity — good — but they DO drive the hull-loss metric, which is why that metric is numpy-version-sensitive (see `03` / FINAL_REVIEW).
3. **No version/length commitment** in the concept normal form (by design — identity is the leaf SET). Sequence integrity (delete/reorder/backdate of the temporal log) requires the separate `AuditLedger` (hash-chain), per `audit_tests.py`.
