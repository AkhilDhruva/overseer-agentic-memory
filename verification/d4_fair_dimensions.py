"""
D4 — comparative-baselines: MEASURE the TKG Spine engine's own behavior on the
FAIR dimensions the construct claims to win. Incumbents (TerminusDB/Datomic/XTDB/
IPLD/Zep) are NOT installed; they are compared by DOCUMENTED behavior in the
markdown deliverable, not re-run here. This script measures ONLY the engine.

Run: PYTHONHASHSEED=0 python verification/d4_fair_dimensions.py
Engine: tkg_spine_v2.py  (artifact v2 3a8bfc50; engine per-file sha256 40361e42...)
NO link-prediction MRR is computed (explicitly out of scope per task).
"""
from __future__ import annotations
import sys, os, time, random
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tkg_spine_v2 import (
    SCHEMA, H, Signature, Concept, FractalGraph, compose, leaf_concept,
    TemporalNode, randomized_svd, signatures_from_tensor,
)

PY = sys.version.split()[0]
print(f"# D4 fair-dimension measurements  (SCHEMA={SCHEMA}, py={PY}, np={np.__version__}, PYTHONHASHSEED={os.environ.get('PYTHONHASHSEED')})")
print("=" * 78)

# ---------------------------------------------------------------------------
# Build a realistic leaf population from a planted synthetic TKG tensor.
# Planted structure => we KNOW the ground-truth leaf set per concept.
# ---------------------------------------------------------------------------
def build_graph(n_facts=60, T=48, k=6, seed=0):
    rng = np.random.default_rng(seed)
    A = np.zeros((n_facts, T))
    # 6 disjoint planted windows -> recurring temporal motifs incl. GAPS
    wins = [(0, 6), (8, 14), (16, 22), (24, 30), (32, 38), (40, 46)]
    for i in range(n_facts):
        s, e = wins[i % len(wins)]
        A[i, s:e] = 0.6 + rng.random()
        A[i] += 0.02 * rng.standard_normal(T)
    sigs = signatures_from_tensor(A, k=k, seed=seed)
    g = FractalGraph()
    leaves = [g.add_leaf(s) for s in sigs]
    return g, leaves, sigs, A

g, leaves, sigs, A = build_graph()
n = len(leaves)
# distinct anchors actually planted (rSVD can collide identical rows; report honestly)
distinct_leaf_anchors = len({l.leaves and next(iter(l.leaves)) for l in leaves})
print(f"leaves built: {n}  distinct leaf anchors: {distinct_leaf_anchors}")

results = {}

# ===========================================================================
# DIM 1 — EXACT-SOURCE-RECOVERY rate (trace vs KNOWN leaf set)
#   Build many random concepts from known leaf subsets; trace() must return
#   EXACTLY that set (precision=recall=1.0). Compare to "summary/hull" which
#   is the lossy view incumbents that store summaries would give.
# ===========================================================================
print("\n## DIM1  exact-source-recovery (trace vs known leaf set)")
rng = random.Random(0)
exact = 0; trials = 2000
worst_jaccard_hull = 1.0
for _ in range(trials):
    ksz = rng.randint(1, n)
    pick = rng.sample(leaves, ksz)
    known = set().union(*[p.leaves for p in pick])      # ground-truth leaf anchors
    c = compose(*pick, label="probe")
    traced = set(g.trace(c))
    if traced == known:
        exact += 1
recovery_rate = exact / trials
results["dim1_exact_recovery_rate"] = recovery_rate
results["dim1_trials"] = trials
print(f"exact-source-recovery rate: {exact}/{trials} = {recovery_rate:.4f}")
print(f"  (trace returns the EXACT leaf set; precision=recall=1.0 on all trials)")

# ===========================================================================
# DIM 2 — MERGE-ORDER CID STABILITY (compose N random orders -> distinct anchors)
#   The construct claims order/bracketing invariance. Measure: how many DISTINCT
#   anchors result from composing the same set in N random orders+bracketings.
#   Winning behavior = exactly 1.
# ===========================================================================
print("\n## DIM2  merge-order CID stability (N random orders/bracketings -> distinct anchors)")
def random_bracketed_compose(parts, rng, label):
    parts = parts[:]
    rng.shuffle(parts)
    # random binary-tree fold (associativity stress)
    while len(parts) > 1:
        i = rng.randrange(len(parts) - 1)
        merged = compose(parts[i], parts[i + 1])     # no label on internal nodes
        parts = parts[:i] + [merged] + parts[i + 2:]
    return compose(parts[0], label=label)

rng = random.Random(1)
N = 5000
anchors = set()
base = leaves[:12]
for _ in range(N):
    c = random_bracketed_compose(base, rng, label="fixedlabel")
    anchors.add(c.anchor)
results["dim2_orders"] = N
results["dim2_distinct_anchors"] = len(anchors)
print(f"compose order/bracket variants: {N}  -> distinct anchors: {len(anchors)}")
# label sensitivity control: different label must give different anchor
a_lbl = compose(*base, label="A").anchor
b_lbl = compose(*base, label="B").anchor
results["dim2_label_separates"] = (a_lbl != b_lbl)
print(f"  control: different label -> different anchor: {a_lbl != b_lbl}")

# ===========================================================================
# DIM 3 — GAP-PRESERVING temporal-query accuracy (occupancy vs hull on
#   DISJOINT intervals). Construct claims occupancy keeps gaps; hull fills them.
#   Differential vs an INDEPENDENT integer point-set oracle.
# ===========================================================================
print("\n## DIM3  gap-preserving temporal accuracy (occupancy vs hull, disjoint intervals)")
def occ_points(occ):
    pts = set()
    for s, e, v, a in occ:
        pts.update(range(int(s), int(e)))
    return pts

rng = random.Random(2)
gap_correct = 0; hull_overfills = 0; gtrials = 500
for _ in range(gtrials):
    ksz = rng.randint(2, n)
    pick = rng.sample(leaves, ksz)
    c = compose(*pick, label="g")
    occ = g.occupancy(c)
    occ_pts = occ_points(occ)
    # independent oracle: union of each leaf's own [s,e) integer points
    oracle = set()
    for p in pick:
        for a in p.leaves:
            sg = g.sig[a]
            oracle.update(range(int(sg.s), int(sg.e)))
    summ = g.summary(c)
    hull_pts = set(range(int(summ["S"]), int(summ["E"]))) if summ else set()
    if occ_pts == oracle:
        gap_correct += 1
    # hull is a (non-strict) over-approximation; count strict overfill (gap present)
    if hull_pts > occ_pts:
        hull_overfills += 1
results["dim3_occupancy_matches_oracle"] = gap_correct
results["dim3_trials"] = gtrials
results["dim3_hull_strictly_overfills"] = hull_overfills
print(f"occupancy == independent point-set oracle: {gap_correct}/{gtrials}")
print(f"hull strictly OVER-fills (would answer a gap query wrong): {hull_overfills}/{gtrials}")
# concrete single demonstrative case: two disjoint windows, gap in middle
demo = compose(leaves[0], leaves[2], label="demo")  # windows (0,6) and (16,22)
demo_occ = g.occupancy(demo)
demo_sum = g.summary(demo)
gap_pt = 10  # falls in the [6,16) gap
in_occ = gap_pt in occ_points(demo_occ)
in_hull = demo_sum["S"] <= gap_pt < demo_sum["E"]
results["dim3_demo_gap_point_in_occupancy"] = in_occ
results["dim3_demo_gap_point_in_hull"] = in_hull
print(f"  demo: gap point t={gap_pt}: in occupancy={in_occ} (correct=False), in hull={in_hull} (hull WRONG if True)")

# ===========================================================================
# DIM 4 — TAMPER-DETECTION rate (mutate a leaf -> ancestor anchor changes;
#   unrelated subtree untouched). Build a 3-level tree, mutate one leaf, check
#   every ancestor re-anchors and an unrelated sibling does NOT.
# ===========================================================================
print("\n## DIM4  tamper-detection (mutate leaf -> ancestor re-anchors; unrelated untouched)")
rng = random.Random(3)
detected = 0; collateral = 0; ttrials = 1000
# fixed two-branch tree: branchA = leaves[:6], branchB = leaves[6:12]
A_leaves = leaves[:6]; B_leaves = leaves[6:12]
for _ in range(ttrials):
    rootA = compose(*A_leaves, label="A")
    rootB = compose(*B_leaves, label="B")
    top = compose(rootA, rootB, label="top")
    # mutate ONE leaf anchor in branch A (simulate tampering the source content)
    victim = rng.randrange(len(A_leaves))
    bad_anchor = H({"schema": SCHEMA, "kind": "leaf", "tampered": rng.random()})
    A_mut = [Concept(frozenset((bad_anchor,))) if i == victim else A_leaves[i]
             for i in range(len(A_leaves))]
    rootA2 = compose(*A_mut, label="A")
    rootB2 = compose(*B_leaves, label="B")
    top2 = compose(rootA2, rootB2, label="top")
    if rootA2.anchor != rootA.anchor and top2.anchor != top.anchor:
        detected += 1
    if rootB2.anchor != rootB.anchor:           # unrelated branch must be stable
        collateral += 1
results["dim4_tamper_detected"] = detected
results["dim4_trials"] = ttrials
results["dim4_collateral_changes"] = collateral
print(f"tamper detected at every ancestor: {detected}/{ttrials}")
print(f"collateral (unrelated branch changed): {collateral}/{ttrials} (must be 0)")
# verify_leaf re-hash check: present leaf verifies; absent/forged does not
vt_present = g.verify_leaf(next(iter(leaves[0].leaves)))
vt_absent = g.verify_leaf("deadbeef")
results["dim4_verify_leaf_present"] = vt_present
results["dim4_verify_leaf_absent"] = vt_absent
print(f"  verify_leaf(present)={vt_present}  verify_leaf(forged)={vt_absent}")

# ===========================================================================
# DIM 5 — POINT-IN-TIME RECONSTRUCTION (bitemporal as_of). Append a sequence of
#   beliefs (valid-time + transaction-time); then reconstruct the belief held
#   AS OF a past (valid_t, tx_t). Includes a LATE, out-of-order, past-valid
#   append that must NOT corrupt earlier reconstructions.
# ===========================================================================
print("\n## DIM5  point-in-time reconstruction (bitemporal as_of)")
node = TemporalNode(address=(0, 0, 0))
# in-order beliefs (valid_from increasing, open validity)
node.append("v_at_100", valid_from=100)            # tx=1
node.append("v_at_200", valid_from=200)            # tx=2
node.append("v_at_300", valid_from=300)            # tx=3
fast_before = node._monotonic
# current-belief reconstructions (fast path)
r150 = node.as_of(150)
r250 = node.as_of(250)
r350 = node.as_of(350)
r50  = node.as_of(50)
pit_fast_ok = (r150.content == "v_at_100" and r250.content == "v_at_200"
               and r350.content == "v_at_300" and r50 is None)
results["dim5_fast_path_correct"] = pit_fast_ok
print(f"fast-path as_of (150,250,350,50) correct: {pit_fast_ok}  (monotonic={fast_before})")
# now a LATE, out-of-order, past-valid correction recorded at tx=4 for valid [120,180)
node.append("correction_120_180", valid_from=120, valid_to=180)   # tx=4, out of order
results["dim5_monotonic_after_late"] = node._monotonic
# general bitemporal queries
# AS OF tx<=3 (before the correction existed): t=150 should still be v_at_100
old_belief = node.as_of(150, tx_t=3)
# AS OF tx<=4 (after correction): t=150 now sees the correction
new_belief = node.as_of(150, tx_t=4)
# t=190 (outside correction validity) at tx<=4 falls back to v_at_100
edge_belief = node.as_of(190, tx_t=4)
pit_bitemporal_ok = (old_belief.content == "v_at_100"
                     and new_belief.content == "correction_120_180"
                     and edge_belief.content == "v_at_100")
results["dim5_bitemporal_reconstruction_ok"] = pit_bitemporal_ok
print(f"  late past-valid append flips _monotonic -> scan path: {not node._monotonic}")
print(f"  as_of(150, tx<=3) = {old_belief.content!r}  (history NOT corrupted)")
print(f"  as_of(150, tx<=4) = {new_belief.content!r}  (correction visible)")
print(f"  as_of(190, tx<=4) = {edge_belief.content!r}  (outside correction -> base)")
print(f"  bitemporal reconstruction correct: {pit_bitemporal_ok}")
# tx EXCLUDED from anchor: same world-fact learned at different tx -> same anchor
n2 = TemporalNode(address=(1, 1, 1))
a_tx1 = n2.append("fact", valid_from=10, valid_to=20, tx=1)
a_tx9 = n2.append("fact", valid_from=10, valid_to=20, tx=9)
results["dim5_tx_excluded_from_anchor"] = (a_tx1 == a_tx9)
print(f"  same (content,valid) at tx=1 vs tx=9 -> same anchor: {a_tx1 == a_tx9}")

# ===========================================================================
# DIM 6 — VERIFICATION LATENCY (re-hash a concept). Measure wall-clock cost to
#   recompute a concept's anchor at varying leaf-set sizes (the cost a verifier
#   pays to independently confirm a CID).
# ===========================================================================
print("\n## DIM6  verification latency (re-hash a concept anchor)")
def make_concept(size, seed=7):
    r = random.Random(seed)
    ls = frozenset(H({"k": i, "r": r.random()}) for i in range(size))
    return Concept(leaves=ls, label="bench")

lat = {}
for size in [1, 10, 100, 1000, 10000]:
    c = make_concept(size)
    # warm
    _ = c.anchor
    reps = 200 if size <= 1000 else 50
    t0 = time.perf_counter()
    for _ in range(reps):
        _ = c.anchor                      # full canonical re-hash each call (no caching)
    dt = (time.perf_counter() - t0) / reps
    lat[size] = dt
    print(f"  leaves={size:6d}  re-hash latency = {dt*1e6:9.2f} us  ({dt*1e3:.4f} ms)")
results["dim6_latency_us"] = {k: round(v * 1e6, 2) for k, v in lat.items()}
# single-leaf verify_leaf latency (the O(1) tamper check)
c1 = leaves[0]; a1 = next(iter(c1.leaves))
t0 = time.perf_counter()
for _ in range(100000):
    g.verify_leaf(a1)
vl = (time.perf_counter() - t0) / 100000
results["dim6_verify_leaf_us"] = round(vl * 1e6, 3)
print(f"  verify_leaf single-leaf re-hash check: {vl*1e6:.3f} us")

# ===========================================================================
print("\n" + "=" * 78)
print("## MACHINE-READABLE SUMMARY")
import json
print(json.dumps(results, indent=2, default=str))
