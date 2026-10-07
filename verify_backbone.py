"""
verify_backbone.py -- adversarial numeric verification of Theorems 1 & 2 on
RANDOM data (not the planted example). Backs the proofs empirically.
"""
import random
from fractal_backbone import (leaf_signature, compose, canonical, hull,
                              disjoint, occ_intersect_length)

rng = random.Random(2025)
N = 20000
t1_viol = t1_O_viol = t1_v_viol = idem_viol = 0
collisions = 0
seen = {}                     # cid -> canonical content
t2_viol = 0
hull_false_conflicts = 0
exact_checks = 0

def rand_leaves():
    m = rng.randint(1, 7)
    leaves, val = [], {}
    for i in range(m):
        s = rng.randint(0, 18); e = s + rng.randint(1, 6)
        # multi-interval leaves too: sometimes two pieces
        ivs = [(s, e)]
        if rng.random() < 0.4:
            s2 = rng.randint(0, 18); ivs.append((s2, s2 + rng.randint(1, 5)))
        v = rng.randint(1, 9)
        lid = f"L{i}"; val[lid] = v
        leaves.append(leaf_signature(lid, ivs, v))
    return leaves, val

def compose_random_order(leaves, val):
    order = leaves[:]; rng.shuffle(order)
    k = rng.randint(1, max(1, len(order)))
    groups = [order[i::k] for i in range(k)]
    sigs = [compose(g, val) for g in groups if g]
    return compose(sigs, val)

for _ in range(N):
    leaves, val = rand_leaves()
    # Theorem 1: two independent random orders/bracketings must agree
    a = compose_random_order(leaves, val)
    b = compose_random_order(leaves, val)
    if a.cid != b.cid: t1_viol += 1
    # ground-truth occupancy = canonical union of all leaf intervals
    gtO = canonical([iv for lf in leaves for iv in lf.O])
    if a.O != gtO: t1_O_viol += 1
    # value = sum of distinct leaf values
    gtL = set().union(*[set(lf.L) for lf in leaves])
    if abs(a.v - sum(val[i] for i in gtL)) > 1e-9: t1_v_viol += 1
    # idempotence
    if compose([a, a], val).cid != a.cid: idem_viol += 1
    # collision audit: same cid must mean same content
    content = (a.O, tuple(sorted(a.L)), round(a.v, 6))
    if a.cid in seen and seen[a.cid] != content: collisions += 1
    seen[a.cid] = content

    # Theorem 2: disjointness exactness + hull false-conflict characterization
    qs = rng.randint(0, 20); qe = qs + rng.randint(1, 4)
    Q = canonical([(qs, qe)])
    exact = (occ_intersect_length(Q, a.O) == 0.0)
    # brute-force point membership on integer grid (intervals are integer here)
    occ_points = set()
    for s, e in a.O:
        occ_points.update(range(int(s), int(e)))
    brute = occ_points.isdisjoint(range(qs, qe))
    if exact != brute: t2_viol += 1
    exact_checks += 1
    if disjoint(Q, a.O) and not disjoint(Q, hull(a.O)):
        hull_false_conflicts += 1

print(f"trials = {N}")
print(f"[T1] order/bracketing-invariance violations      : {t1_viol}")
print(f"[T1] occupancy == canonical-union violations      : {t1_O_viol}")
print(f"[T1] value == distinct-leaf-sum violations        : {t1_v_viol}")
print(f"[T1] idempotence violations                       : {idem_viol}")
print(f"[cid] content-id collisions (distinct content)    : {collisions}  (unique ids seen: {len(seen)})")
print(f"[T2] disjointness-exactness violations vs brute    : {t2_viol} / {exact_checks}")
print(f"[T2] cases where hull falsely conflicts but O does not (expected >0): {hull_false_conflicts}")
ok = (t1_viol==t1_O_viol==t1_v_viol==idem_viol==collisions==t2_viol==0) and hull_false_conflicts>0
print(f"\nVERDICT: {'ALL THEOREM CHECKS PASS' if ok else 'FAILURE DETECTED'}")
