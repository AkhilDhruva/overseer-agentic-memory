"""
Mutation sanity check (Phase 2): prove the property tests are NON-VACUOUS by
injecting bugs and confirming the test predicates catch them.
Run: PYTHONHASHSEED=0 python verification/phase2_mutation_check.py
"""
import sys, os, json, hashlib, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tkg_spine_v2 as T
from tkg_spine_v2 import SCHEMA, H, Signature, compose, leaf_concept

def sig(uid): return Signature(0,1,1.0,0, H({"schema":SCHEMA,"kind":"leaf","src":uid}))
def lc(uid): return leaf_concept(sig(uid))
leaves = [lc(f"f{i}") for i in range(8)]
base = compose(*leaves, label="L").anchor
caught = {}

# ---- M1: constant hash (kills tamper-evidence + differential oracle) ----
orig_H = T.H
T.H = lambda obj: "CONSTANT"
try:
    tampered = leaves[:]; tampered[3] = lc("f3_TAMPER")
    # tamper predicate: changed leaf must change anchor
    tamper_pred_holds = (compose(*tampered, label="L").anchor != compose(*leaves, label="L").anchor)
    caught['M1_tamper_test_catches_constant_hash'] = (tamper_pred_holds is False)  # predicate FAILS -> test catches mutant
finally:
    T.H = orig_H

# ---- M2: order-sensitive identity (kills T1 invariance) ----
def mutant_order_anchor(concepts):
    acc = "g"
    for c in concepts:                      # insertion-order fold (non-canonical)
        for a in c.leaves:
            acc = hashlib.sha256((acc+a).encode()).hexdigest()
    return acc
o1 = leaves[:]; random.Random(1).shuffle(o1)
o2 = leaves[:]; random.Random(2).shuffle(o2)
t1_pred_holds = (mutant_order_anchor(o1) == mutant_order_anchor(o2))   # T1 says these must be equal
caught['M2_T1_test_catches_order_sensitivity'] = (t1_pred_holds is False)  # predicate FAILS -> test catches mutant

# ---- control: the REAL implementation satisfies both predicates ----
real_tamper = (compose(*([lc("f3_TAMPER") if i==3 else leaves[i] for i in range(8)]), label="L").anchor != base)
real_t1 = (compose(*o1, label="L").anchor == compose(*o2, label="L").anchor)

print("MUTATION SANITY CHECK")
for k,v in caught.items():
    print(f"  [{'OK' if v else 'VACUOUS'}] {k}: mutant is caught = {v}")
print(f"  [control] real impl passes tamper={real_tamper}, T1={real_t1} (both must be True)")
ok = all(caught.values()) and real_tamper and real_t1
print(f"\n  tests are {'NON-VACUOUS (catch injected bugs) and pass on real code' if ok else 'PROBLEM'}")
sys.exit(0 if ok else 1)
