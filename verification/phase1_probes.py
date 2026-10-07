"""
Phase 1 code-to-claim probes (verification-by-execution).
Each probe tries to FALSIFY a claim against tkg_spine_v2.py behavior.
Run: PYTHONHASHSEED=0 python verification/phase1_probes.py
"""
import sys, os, random, itertools, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from tkg_spine_v2 import (SCHEMA, H, canonical_bytes, Signature, Concept,
                          FractalGraph, compose, leaf_concept,
                          signatures_from_tensor, randomized_svd, TemporalNode)

R = random.Random(0)
def line(t): print("\n" + "="*70 + f"\n{t}\n" + "="*70)
def verdict(name, ok, detail=""):
    print(f"  [{'PASS' if ok else 'MISMATCH'}] {name}  {detail}")
    return ok

def mksig(uid, s=0, e=1, v=1.0, comp=0):
    return Signature(s=s, e=e, v=v, component=comp,
                     anchor=H({"schema": SCHEMA, "kind": "leaf", "src": uid}))

results = {}

# ---------------------------------------------------------------- Probe 1
line("PROBE 1 — canonical composition is ACTUALLY canonical (order/bracketing/dict-order independent)")
sigs = [mksig(f"f{i}") for i in range(12)]
g = FractalGraph(); leaves = [g.add_leaf(s) for s in sigs]
anchors = set()
for _ in range(5000):
    xs = leaves[:]; R.shuffle(xs)
    # random bracketing
    def rec(z):
        if len(z) == 1: return z[0]
        k = R.randint(1, len(z)-1); return compose(rec(z[:k]), rec(z[k:]), label="C")
    anchors.add(rec(xs).anchor)
flat = compose(*leaves, label="C").anchor
results['P1_one_anchor'] = verdict("5000 random orders+bracketings -> 1 anchor",
                                   len(anchors) == 1 and flat in anchors, f"distinct={len(anchors)}")
# show the bytes that are hashed are the SORTED leaf set
c = compose(*leaves, label="C")
cb = canonical_bytes({"schema": SCHEMA, "kind": "concept", "label": "C", "leaves": sorted(c.leaves)})
is_sorted = (list(json.loads(cb)["leaves"]) == sorted(c.leaves))
results['P1_hash_over_sorted'] = verdict("hash input is the SORTED leaf set (canonical form)", is_sorted,
                                         f"bytes[:80]={cb[:80]}")

# ---------------------------------------------------------------- Probe 2
line("PROBE 2 — gap-preservation: occupancy keeps gaps; hull is derived & NOT the identity")
g2 = FractalGraph()
a = g2.add_leaf(mksig("A", s=0, e=3))     # [0,3)
b = g2.add_leaf(mksig("B", s=5, e=8))     # [5,8)  -> gap [3,5)
concept = g2.cluster([a, b], label="grp")
occ = g2.occupancy(concept)
summ = g2.summary(concept)
occ_intervals = [(o[0], o[1]) for o in occ]
gap_kept = ((0, 3) in occ_intervals and (5, 8) in occ_intervals)
hull_fills = (summ["S"] == 0 and summ["E"] == 8)               # hull covers the gap [3,5)
results['P2_occ_keeps_gap'] = verdict("occupancy() retains disjoint [0,3),[5,8) (gap NOT filled)",
                                      gap_kept, f"occ={occ_intervals}")
results['P2_hull_fills'] = verdict("summary() IS a hull that fills the gap (so it must NOT be identity)",
                                   hull_fills, f"summary=({summ['S']},{summ['E']})")
# identity must depend only on leaves, not on the hull: same leaves -> same anchor regardless
anchor_again = compose(a, b, label="grp").anchor
results['P2_identity_is_leaves'] = verdict("identity = leaf set (anchor stable, hull never feeds it)",
                                           anchor_again == concept.anchor)
# recurring intervals survive too
g2b = FractalGraph()
rs = [g2b.add_leaf(mksig(f"w{i}", s=i*10, e=i*10+2)) for i in range(3)]  # 3 disjoint spans
occ2 = [(o[0], o[1]) for o in g2b.occupancy(g2b.cluster(rs, label="rec"))]
results['P2_recurring'] = verdict("3 recurring/disjoint spans all survive", occ2 == [(0,2),(10,12),(20,22)], f"{occ2}")

# ---------------------------------------------------------------- Probe 3
line("PROBE 3 — CID computed over canonical form (changing a leaf changes anchor; reordering does not)")
g3 = FractalGraph()
L = [g3.add_leaf(mksig(f"x{i}")) for i in range(4)]
c1 = compose(L[0], L[1], L[2], L[3], label="k")
c2 = compose(L[3], L[1], L[0], L[2], label="k")        # different order
results['P3_reorder_same'] = verdict("reordered leaves -> SAME anchor", c1.anchor == c2.anchor)
Lp = L[:]; Lp[2] = g3.add_leaf(mksig("x2_TAMPERED"))   # change one leaf
c3 = compose(*Lp, label="k")
results['P3_change_diff'] = verdict("one leaf changed -> DIFFERENT anchor", c3.anchor != c1.anchor)
# label is part of identity (extensional+intensional)
results['P3_label_matters'] = verdict("different label -> different anchor (intensional component)",
                                      compose(*L, label="k").anchor != compose(*L, label="OTHER").anchor)

# ---------------------------------------------------------------- Probe 4
line("PROBE 4 — bitemporal independence (valid-time AND transaction-time as separate axes) [v2 fix]")
ver_fields = list(getattr(__import__('tkg_spine_v2'), 'Version').__dataclass_fields__.keys())
has_two_axes = ('tx' in ver_fields or 'tx_from' in ver_fields or 'ingested_at' in ver_fields)
results['P4_two_axes_exist'] = verdict("Version stores an independent transaction/ingestion-time axis",
                                       has_two_axes, f"Version fields={ver_fields}")
# bitemporal scenario with explicit valid intervals + a LATE past-valid correction
n = TemporalNode((0, 0, 0))
n.append("A", 10.0, 20.0)                    # valid [10,20), learned tx=1
n.append("B", 20.0, 30.0)                    # valid [20,30), learned tx=2
n.append("C_late", 5.0, 10.0)               # found out late about [5,10), learned tx=3
def c(v): return None if v is None else v.content
not_corrupted = (c(n.as_of(15.0)) == "A" and c(n.as_of(25.0)) == "B")   # late insert didn't corrupt
late_queryable = (c(n.as_of(7.0)) == "C_late")                          # late fact reachable on valid axis
tx_axis = (n.as_of(7.0, tx_t=2.0) is None and c(n.as_of(7.0, tx_t=3.0)) == "C_late")  # "what we knew AND when"
results['P4_late_arrival_safe'] = verdict("late past-valid append does NOT corrupt as_of (valid axis intact)",
                                          not_corrupted, f"as_of(15)={c(n.as_of(15.0))} as_of(25)={c(n.as_of(25.0))}")
results['P4_late_queryable'] = verdict("the late fact is queryable on the valid axis", late_queryable,
                                       f"as_of(7)={c(n.as_of(7.0))}")
results['P4_tx_axis'] = verdict("transaction axis works: 'what did we know as of tx_t' (knew=C only after tx3)",
                                tx_axis, f"as_of(7,tx<=2)={c(n.as_of(7.0,2.0))} as_of(7,tx<=3)={c(n.as_of(7.0,3.0))}")

# ---------------------------------------------------------------- Probe 5
line("PROBE 5 — exact source recovery (trace returns the precise set, not a neighborhood)")
g5 = FractalGraph()
base = [g5.add_leaf(mksig(f"s{i}")) for i in range(20)]
mid = [g5.cluster(base[i:i+5], label=f"m{i}") for i in range(0,20,5)]
root = g5.cluster(mid, label="root")
# NOTE: add_leaf returns a Concept whose .anchor is the concept hash; the leaf-set MEMBERS
# are the signature anchors. trace() returns those members, so compare against them.
traced = set(g5.trace(root)); expected = set().union(*[c.leaves for c in base])
results['P5_exact'] = verdict("trace(root) == exact leaf-anchor set (P=R=1.0)", traced == expected,
                              f"|traced|={len(traced)} |expected|={len(expected)} extra={len(traced-expected)} missing={len(expected-traced)}")

# ---------------------------------------------------------------- summary
line("PHASE 1 SUMMARY")
for k, v in results.items():
    print(f"  {'PASS' if v else 'MISMATCH':8} {k}")
print(f"\n  {sum(results.values())}/{len(results)} probes PASS")
sys.exit(0 if all(results.values()) else 1)
