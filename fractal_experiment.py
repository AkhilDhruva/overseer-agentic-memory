"""
fractal_experiment.py  --  empirical validation of the signature algebra.

  A. ALGEBRA  -- Theorem 1 (order/bracketing invariance), Merkle trace-back,
                 multi-parent DAG, and Theorem 2 (semilattice beats convex-hull
                 on cross-scale fit).

NOTE: the former Demo B (cross-scale self-similarity / CR contrast) and Demo C
(box-counting fractal dimension) have been REMOVED — self-similarity is out of
scope for this project. Only the algebra validation remains.
"""

import random
from fractal_backbone import (leaf_signature, compose, hull, disjoint,
                              canonical, DAGStore)

PASS = lambda b: "PASS" if b else "FAIL"


# ===========================================================================
# A. ALGEBRA  (Theorem 1 + Theorem 2 + Merkle trace-back)
# ===========================================================================
def demo_algebra():
    print("=" * 78)
    print("A. SIGNATURE ALGEBRA  (Theorem 1 + Theorem 2 + Merkle trace-back)")
    print("=" * 78)

    # geochemistry leaves: domains with planted GAPS
    val = {"p1": 3, "p2": 4, "c1": 5, "c2": 2, "g1": 6, "g2": 4, "x1": 7}
    p1 = leaf_signature("p1", [(0, 3)], val["p1"])
    p2 = leaf_signature("p2", [(5, 8)], val["p2"])     # physics gap [3,5)
    c1 = leaf_signature("c1", [(8, 10)], val["c1"])
    c2 = leaf_signature("c2", [(14, 16)], val["c2"])   # chemistry gap [10,14)
    g1 = leaf_signature("g1", [(16, 20)], val["g1"])
    g2 = leaf_signature("g2", [(20, 24)], val["g2"])
    x1 = leaf_signature("x1", [(10, 14)], val["x1"])   # cross-link: fills chem gap

    physics = compose([p1, p2], val)
    chemistry = compose([c1, c2, x1], val)             # x1 also a chemistry member
    geology = compose([g1, g2, x1], val)               # ... and a geology member (multi-parent)

    # ---- Theorem 1: order / bracketing invariance (full content-id) ----
    leaves = [p1, p2, c1, c2, g1, g2, x1]
    flat = compose(leaves, val)
    nested = compose([physics, chemistry, geology], val)
    rng = random.Random(0)
    ids = set()
    for _ in range(200):
        order = leaves[:]; rng.shuffle(order)
        k = rng.randint(1, 3)
        groups = [order[i::k] for i in range(k)]
        sigs = [compose(g, val) for g in groups if g]
        ids.add(compose(sigs, val).cid)
    inv = (len(ids) == 1) and (flat.cid == nested.cid) and (next(iter(ids)) == flat.cid)
    print(f"[T1] 202 random orders/bracketings -> one identical content-id : {PASS(inv)}")
    print(f"     geochemistry cid = {flat.cid}   |L|={len(flat.L)}  value={flat.v}")

    # idempotence
    idem = compose([flat, flat], val).cid == flat.cid
    print(f"[T1] idempotence  compose(s,s)=s                              : {PASS(idem)}")

    # ---- Merkle trace-back at every scale (incl. multi-parent x1) ----
    store = DAGStore()
    for s in [p1, p2, c1, c2, g1, g2, x1]:
        store.put(s)
    store.put(physics, [p1, p2]); store.put(chemistry, [c1, c2, x1])
    store.put(geology, [g1, g2, x1]); store.put(flat, [physics, chemistry, geology])
    traced = store.trace_leaves(flat.cid)
    tb = traced == {"p1", "p2", "c1", "c2", "g1", "g2", "x1"}
    multi = ("x1" in store.node[chemistry.cid].L) and ("x1" in store.node[geology.cid].L)
    print(f"[Merkle] geochemistry traces back to exact sources            : {PASS(tb)}")
    print(f"[Merkle] cross-link x1 is reachable from TWO parents (DAG)     : {PASS(multi)}")

    # ---- Theorem 2: semilattice vs convex-hull on a gap query ----
    query = canonical([(3, 5)])                 # a fact that fits physics' gap
    semi_ok = disjoint(physics.O, query)        # exact: free
    hull_ok = disjoint(hull(physics.O), query)  # hull says conflict
    print(f"[T2] query [3,5) vs physics O={physics.O}")
    print(f"     semilattice admits it (correct) = {semi_ok} ; hull admits it = {hull_ok}"
          f"  -> hull false-conflict : {PASS(semi_ok and not hull_ok)}")
    return inv and idem and tb and multi and (semi_ok and not hull_ok)


if __name__ == "__main__":
    ok = demo_algebra()
    print("\n" + "=" * 78)
    print(f"ALGEBRA VALIDATION: {'PASS' if ok else 'SEE FAILURES'}")
    print("=" * 78)
