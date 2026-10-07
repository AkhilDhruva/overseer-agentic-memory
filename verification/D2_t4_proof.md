# D2 — Mechanical check of T4 (B→C well-definedness). Verdict: MEASURED (strong), NOT proven.

Engine: `tkg_spine_v2.py` `40361e42` (≡ artifact v2 `3a8bfc50` / v3 `08161e36`). Script: `verification/d2_t4_z3.py` → `verification/_d2_z3_out.txt`. z3 4.16.0.

**T4 (target):** a canonical summary has a *stable* content address (order/bracketing-invariant) that *distinguishes* non-equivalent source sets — modulo the hash's collision-resistance.

The gate (per the action plan): `PROVEN` requires a faithful **unsat-on-the-negation of the real property**. I split T4 into parts, machine-checked each, and judged faithfulness. The result is that the **honest** label is `MEASURED (strong)`.

## Z3 results
| Check | Encodes | Result | Reading |
|---|---|---|---|
| 1 — sufficiency | order + bracketing + idempotence invariance of `addr(set-union)` | **unsat on negation** | valid, **but near-trivial** (see faithfulness) |
| 2 — distinguishing (conditional) | injective-`addr` ⇒ (different sets → different address) | **unsat** | the dependency holds *given* the assumption |
| 3 — assumption is required | ∃ two different sets with equal address, *without* the assumption | **sat** | Z3 finds a collision model ⇒ the crypto assumption is **load-bearing**, not removable |
| 4 — unbounded injectivity by Z3 alone | serialize injective for all sizes (no definition / induction) | **sat (not unsat)** | Z3 does **not** close it — needs induction; full PROVEN unreachable this way |

## Faithfulness assessment (the part I personally vetted — this is why no PROVEN)
- **Check 1 is mechanically unsat but it is NOT a faithful proof of the whole of T4.** It proves only: *if* composition is set-union *and* the address is a function of the resulting set, *then* the address is order/bracketing/idempotence-invariant. That implication is essentially congruence over an associative-commutative-idempotent operator — Z3 discharges it instantly. The substantive content — that the **implementation actually realizes** "address = function-of(set-union)" — is established by **execution** (`phase1_probes.py` P1–P3: `compose` = frozenset union; `anchor` = `H(sorted(leaves))`), not by Z3. So Check 1 mechanizes the easy half; the weight sits on empirically-verified modeling assumptions. Labeling T4 `PROVEN` on this basis would be precisely the "unsat for a trivial/encoding reason, not the theorem" failure the gate is designed to stop.
- **Check 3 is the genuinely useful machine result.** It proves (sat = a concrete model exists) that the *distinguishing* half is **false without** the collision-resistance assumption. So that assumption is irreducible and must be stated in the paper; it cannot be discharged.
- **Check 4 confirms** the non-cryptographic remainder (serialization injectivity for all finite sizes) needs an inductive proof Z3 does not provide.

## Honest conclusion
- **T4 = MEASURED (strong).** Backing: −B ablation (1 vs 2000 addresses), Phase-1 probes (canonical form, hash-over-sorted-set, tamper, exact recovery), the property suite (`tests/`), and the Z3 sufficiency fragment (Check 1). The distinguishing half is sound **conditional on SHA-256 collision-resistance** (stated assumption; Check 3 shows it is necessary).
- **NOT `PROVEN`.** No faithful unbounded unsat-on-negation of the full theorem exists: the sufficiency fragment is trivial-given-the-model, and the distinguishing half rests on an unprovable cryptographic assumption. A Lean/Coq proof of the *non-crypto* fragment (sorted finite set ⇒ canonical, injective serialization) is the only path to upgrade — left as future work; it would still ship alongside the explicit hash assumption.
- This is the documented "machine-check did not close" outcome the plan endorses; T4 ships as a clearly-labeled strong-measured claim with the hash assumption stated. **It does not weaken the paper** — the −B ablation already demonstrates the dependency empirically.
