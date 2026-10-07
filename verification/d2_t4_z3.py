"""
D2 — mechanical check of T4 (B->C well-definedness) with Z3.
T4: a canonical summary has a stable address (order/bracketing-invariant) that
    distinguishes non-equivalent source sets (modulo hash collision-resistance).

We split T4 into its logical parts and check each with Z3, then judge faithfulness
HONESTLY. Only a faithful unsat-on-negation of the *real* property earns PROVEN.

Run: python verification/d2_t4_z3.py
"""
import z3
print("z3", z3.get_version_string())
out = {}

# Model: a concept's identity is its leaf SET; compose = set union; the content
# address is a function of the set. (Both modeling facts are verified by execution
# in phase1_probes.py: anchor = H(sorted(frozenset)), compose = frozenset union.)
Elem = z3.DeclareSort('Elem')
SetT = z3.ArraySort(Elem, z3.BoolSort())     # set as characteristic predicate
Hash = z3.DeclareSort('Hash')
addr = z3.Function('addr', SetT, Hash)       # addr is a FUNCTION of the set
def U(x, y): return z3.SetUnion(x, y)

# ---- CHECK 1: SUFFICIENCY — order & bracketing invariance (unbounded) ----
A, B, C = z3.Consts('A B C', SetT)
goal1 = z3.And(
    addr(U(A, U(B, C))) == addr(U(U(A, B), C)),     # bracketing
    addr(U(A, U(B, C))) == addr(U(C, U(B, A))),     # order
    addr(U(A, A)) == addr(A),                        # idempotence
)
s1 = z3.Solver(); s1.add(z3.Not(goal1))
out['check1_sufficiency'] = str(s1.check())          # expect unsat => goal valid (unbounded)

# ---- CHECK 2: DISTINGUISHING — conditional on the injective-address assumption ----
# T4's "different sources -> different address" holds GIVEN addr injective
# (= injective canonical serialization AND collision-resistant hash, the STATED assumption).
X, Y = z3.Consts('X Y', SetT)
inj = z3.ForAll([X, Y], z3.Implies(addr(X) == addr(Y), X == Y))   # the assumption
P, Q = z3.Consts('P Q', SetT)
s2 = z3.Solver(); s2.add(inj)
s2.add(z3.Not(z3.Implies(P != Q, addr(P) != addr(Q))))           # negate distinctness
out['check2_distinguishing_given_assumption'] = str(s2.check())  # expect unsat (conditional)

# ---- CHECK 3: is the distinguishing property UNCONDITIONALLY true? (it must NOT be) ----
# Without the injectivity assumption, Z3 should find a MODEL where two different sets
# share an address (a hash collision). Finding sat here proves the assumption is REQUIRED
# (i.e., T4's distinguishing half cannot be proven without the crypto assumption).
s3 = z3.Solver()
s3.add(P != Q, addr(P) == addr(Q))           # two different sets, same address
out['check3_collision_is_satisfiable'] = str(s3.check())   # expect sat => assumption is load-bearing

# ---- CHECK 4: UNBOUNDED serialization injectivity via induction (expected to NOT close) ----
# The non-crypto part of T4 is that the canonical serialization is injective on finite sets.
# Proving this for ALL sizes needs induction over the set/sequence, which Z3 does not do.
# We attempt a quantified sequence statement and report Z3's verdict honestly.
Seq = z3.SeqSort(z3.IntSort())
f = z3.Function('serialize', Seq, z3.StringSort())
a, b = z3.Consts('a b', Seq)
s4 = z3.Solver(); s4.set("timeout", 8000)
# claim: serialize injective  (we DON'T define serialize, so this is unprovable as stated —
# it stands in for "needs a real inductive proof"); expect unknown/sat, NOT a clean unsat.
s4.add(z3.Not(z3.ForAll([a, b], z3.Implies(f(a) == f(b), a == b))))
out['check4_unbounded_injectivity'] = str(s4.check())   # expect unknown or sat (does NOT close)

print("\nRESULTS")
for k, v in out.items():
    print(f"  {k:42} -> {v}")

# ---- honest verdict ----
suff = out['check1_sufficiency'] == 'unsat'
dist = out['check2_distinguishing_given_assumption'] == 'unsat'
need = out['check3_collision_is_satisfiable'] == 'sat'
full = out['check4_unbounded_injectivity'] == 'unsat'
print("\nVERDICT")
print(f"  sufficiency (order/bracketing/idempotence) machine-checked unsat-on-negation: {suff}")
print(f"  distinguishing holds GIVEN injective-address assumption: {dist}")
print(f"  collision satisfiable without the assumption (=> assumption is required): {need}")
print(f"  full unbounded injectivity closed by Z3 alone: {full}  (expected False — needs induction)")
print("  => T4 label: MEASURED (strong). The SUFFICIENCY fragment is mechanically valid, but")
print("     it is near-trivial (set-union is AC + addr is a function of the set), and the")
print("     DISTINGUISHING half rests on a cryptographic collision-resistance ASSUMPTION that")
print("     is not provable. No faithful unbounded unsat-on-negation of the FULL theorem exists,")
print("     so T4 is NOT labeled PROVEN.")
