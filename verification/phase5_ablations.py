"""
Phase 5 ablations. The -B ablation is the load-bearing experiment:
it shows canonical composition is NECESSARY for stable summary addresses (B->C / T4).
Run: PYTHONHASHSEED=0 python verification/phase5_ablations.py
"""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tkg_spine_v2 import SCHEMA, H, Signature, FractalGraph, compose

R = random.Random(0)
def mksig(uid, s=0, e=1, v=1.0):
    return Signature(s=s, e=e, v=v, component=0, anchor=H({"schema": SCHEMA, "kind": "leaf", "src": uid}))

# ---- the real (canonical, Leg B) summary address: H over the SORTED leaf set ----
def canonical_anchor(leaf_anchors):
    return H({"schema": SCHEMA, "kind": "concept", "label": "S", "leaves": sorted(leaf_anchors)})

# ---- the -B ablation: an order-SENSITIVE merge (hash leaves in INSERTION ORDER) ----
# This is the realistic "heuristic merge" a system without a canonical normal form would use:
# fold children left-to-right, committing arrival order into the address.
def naive_order_sensitive_anchor(leaf_anchors_in_order):
    acc = "genesis"
    for a in leaf_anchors_in_order:
        acc = H({"prev": acc, "next": a})   # order-dependent fold
    return acc

print("="*72)
print("PHASE 5 — ABLATIONS")
print("="*72)

# ============================================================ -B
print("\n[-B] remove canonical composition -> CIDs unstable across ingestion order")
N_LEAVES = 12
N_ORDERS = 2000
leaves = [mksig(f"f{i}").anchor for i in range(N_LEAVES)]
canon_addrs, naive_addrs = set(), set()
for _ in range(N_ORDERS):
    order = leaves[:]; R.shuffle(order)
    canon_addrs.add(canonical_anchor(order))          # Leg B present
    naive_addrs.add(naive_order_sensitive_anchor(order))  # Leg B removed
print(f"   same {N_LEAVES}-leaf concept assembled in {N_ORDERS} random ingestion orders:")
print(f"     canonical (Leg B present): distinct summary addresses = {len(canon_addrs)}")
print(f"     -B (order-sensitive merge): distinct summary addresses = {len(naive_addrs)}")
B_ok = (len(canon_addrs) == 1 and len(naive_addrs) > 1)
print(f"   [{'PASS' if B_ok else 'FAIL'}] B->C dependency demonstrated: canonicality is NECESSARY for a stable address")

# dedup consequence: two agents discover the SAME knowledge in different orders
o1 = leaves[:]; R.shuffle(o1)
o2 = leaves[:]; R.shuffle(o2)
dedup_canon = canonical_anchor(o1) == canonical_anchor(o2)
dedup_naive = naive_order_sensitive_anchor(o1) == naive_order_sensitive_anchor(o2)
print(f"   dedup of identical knowledge: canonical={dedup_canon} (should be True)  -B={dedup_naive} (shows it breaks)")

# ============================================================ -gap
print("\n[-gap] collapse intervals to a hull -> wrong point-in-time membership")
g = FractalGraph()
a = g.add_leaf(mksig("A", s=0, e=3))    # active [0,3)
b = g.add_leaf(mksig("B", s=5, e=8))    # active [5,8)  -> idle gap [3,5)
c = g.cluster([a, b], label="grp")
def member_faithful(t):  # truth: some contained fact active at t
    return any(s <= t < e for (s, e, *_ ) in g.occupancy(c))
def member_hull(t):
    su = g.summary(c); return su["S"] <= t < su["E"]
queries = [1, 4, 6]   # t=4 lands in the idle gap
rows = [(t, member_faithful(t), member_hull(t)) for t in queries]
print("     t   faithful  hull   (faithful is ground truth)")
wrong = 0
for t, f, h in rows:
    bad = (f != h)
    wrong += bad
    print(f"     {t}   {str(f):8} {str(h):6} {'<- HULL WRONG' if bad else ''}")
gap_ok = (rows[1] == (4, False, True))   # t=4: truly inactive, hull says active
print(f"   [{'PASS' if gap_ok else 'FAIL'}] hull gives >=1 wrong point-in-time answer (t=4 in filled gap); faithful correct")

# ============================================================ -bitemporal (pointer)
print("\n[-bitemporal] single-axis log: out-of-order valid-time append corrupts as_of")
print("   demonstrated in phase1_probes.py Probe 4 (Version has no transaction-time axis;")
print("   _starts becomes unsorted on a late past-valid append, breaking the bisect invariant).")

print("\n" + "="*72)
ok = B_ok and gap_ok
print(f"ABLATIONS: -B {'PASS' if B_ok else 'FAIL'} | -gap {'PASS' if gap_ok else 'FAIL'} | -bitemporal see Probe 4")
sys.exit(0 if ok else 1)
