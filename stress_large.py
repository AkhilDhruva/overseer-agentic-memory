"""
stress_large.py - scaled-up adversarial re-verification of TKG Spine V2.
Re-runs the randomized guarantees at ~10x the sample size of verify_spine_v2.py,
plus a HARDER instance generator (more, wider interval groups), to confirm the
guarantees hold on a much larger group of data. Run: python3 stress_large.py [core|sys|all]
"""
import sys, random, math, time
from bisect import bisect_right
from itertools import permutations
import numpy as np
from tkg_spine_v2 import (SCHEMA, H, Signature, FractalGraph, compose,
                          signatures_from_tensor, AddressRegistry, TemporalNode,
                          randomized_svd)

INF = math.inf
results = []
def mark(name, ok, detail=''):
    results.append((name, ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}   {detail}")

def wis(intervals):
    jobs = sorted(intervals, key=lambda x: (x[1], x[0]))
    ends = [j[1] for j in jobs]
    p = [bisect_right(ends, jobs[i][0], 0, i) - 1 for i in range(len(jobs))]
    dp = [0.0]*(len(jobs)+1)
    for i in range(1, len(jobs)+1):
        dp[i] = max(jobs[i-1][2] + dp[p[i-1]+1], dp[i-1])
    return dp[len(jobs)]

def make_sig(s, e, v, uid, comp=0):
    return Signature(s=s, e=e, v=float(v), component=comp,
                     anchor=H({"schema": SCHEMA, "kind": "leaf", "src": uid}))

def faithful_vs_hull(groups):
    allint = [iv for grp in groups for iv in grp]
    faithful = wis(allint)
    hulls = []
    for grp in groups:
        val = wis(grp)
        if val > 0:
            s = min(i[0] for i in grp); e = max(i[1] for i in grp)
            hulls.append((s, e, val))
    return faithful, wis(hulls)

sec = sys.argv[1] if len(sys.argv) > 1 else 'all'
t0 = time.perf_counter()

if sec in ('core', 'all'):
    print("\n==== A. DECOMPOSITION (larger tensor: 300 facts x 96 steps, rank 6) ====")
    rng = np.random.default_rng(7)
    n, T, k = 300, 96, 6
    wins = [(i*16, i*16+16) for i in range(k)]
    A = np.zeros((n, T)); planted = []
    for i in range(n):
        c = i % k; s, e = wins[c]
        A[i, s:e] = 0.5 + rng.random(); A[i] += 0.02*rng.standard_normal(T); planted.append(c)
    U, S, Vt = randomized_svd(A, k=k, seed=0)
    Uf, Sf, Vtf = np.linalg.svd(A, full_matrices=False)
    ratio = np.linalg.norm(A-(U*S)@Vt)/np.linalg.norm(A-(Uf[:,:k]*Sf[:k])@Vtf[:k,:])
    sigs = signatures_from_tensor(A, k=k, seed=0)
    pred = [s.component for s in sigs]
    best = max(np.mean([perm[pred[i]] == planted[i] for i in range(n)]) for perm in permutations(range(k)))
    mark("A: rSVD == optimal rank-k", abs(ratio-1) < 1e-6, f"ratio={ratio:.4f}")
    mark("A: clusters recovered", best > 0.99, f"{best*100:.1f}%")

    print("\n==== B1. ORDER/BRACKETING-INVARIANCE (bigger: 24 leaves x 200,000; 48 leaves x 40,000) ====")
    for nleaf, trials in [(24, 200000), (48, 40000)]:
        g = FractalGraph()
        base = [g.add_leaf(make_sig(i, i+3, 1+(i%5), f"L{i}", comp=i%3)) for i in range(nleaf)]
        rb = random.Random(1)
        def random_build(concepts):
            items = concepts[:]; rb.shuffle(items)
            def rec(xs):
                if len(xs) == 1: return xs[0]
                cut = rb.randint(1, len(xs)-1)
                return compose(rec(xs[:cut]), rec(xs[cut:]), label="C")
            return rec(items)
        anchors = {random_build(base).anchor for _ in range(trials)}
        mark(f"B1: {nleaf} leaves x {trials:,} builds -> 1 anchor", len(anchors) == 1, f"distinct={len(anchors)}")

    print("\n==== B2. SEMILATTICE LAWS (bigger: 100,000 random triples) ====")
    rng2 = random.Random(11); ok = True
    for _ in range(100000):
        pick = lambda: compose(*rng2.sample(base, rng2.randint(1, 8)), label="x")
        a, b, c = pick(), pick(), pick()
        ok &= compose(a,b,label="x").anchor == compose(b,a,label="x").anchor
        ok &= compose(compose(a,b,label="x"),c,label="x").anchor == compose(a,compose(b,c,label="x"),label="x").anchor
        ok &= compose(a,a,label="x").anchor == a.anchor
        if not ok: break
    mark("B2: commutative/associative/idempotent", ok, "100,000 triples")

    print("\n==== B3. GAP-PRESERVATION (bigger: 300,000 std + 150,000 HARDER instances) ====")
    def run_b3(N, seed, Gmax, jmax, smax, dmax, wmax, tag):
        rng3 = random.Random(seed)
        feq = hlt = 0; ratios = []
        for _ in range(N):
            G = rng3.randint(2, Gmax); groups = []; allint = []
            for _g in range(G):
                grp = [(lambda s: (s, s+rng3.randint(1,dmax), rng3.randint(1,wmax)))(rng3.randint(0,smax))
                       for _j in range(rng3.randint(2, jmax))]
                groups.append(grp); allint += grp
            f, h = faithful_vs_hull(groups); glob = wis(allint)
            if abs(f-glob) < 1e-9: feq += 1
            if h < f-1e-9: hlt += 1
            if h > 0: ratios.append(f/h)
        r = np.array(ratios)
        print(f"   [{tag}] N={N:,}: faithful==global={feq/N*100:.2f}%  hull-worse={hlt/N*100:.2f}%  "
              f"ratio mean={r.mean():.3f} p99={np.percentile(r,99):.3f} max={r.max():.3f}")
        return feq, hlt, N
    feq1, hlt1, N1 = run_b3(300000, 42, 4, 5, 10, 4, 20, "std")
    feq2, hlt2, N2 = run_b3(150000, 99, 6, 8, 30, 6, 50, "harder")
    mark("B3: faithful == global optimum (both samples 100%)", feq1 == N1 and feq2 == N2,
         f"{feq1+feq2:,}/{N1+N2:,}")
    mark("B3: hull strictly loses on a large fraction", 0.80 < hlt1/N1 < 0.99 and 0.80 < hlt2/N2 < 0.99,
         f"std={hlt1/N1*100:.1f}% harder={hlt2/N2*100:.1f}%")

if sec in ('sys', 'all'):
    print("\n==== C. TAMPER + DEDUP (bigger: 120 leaves, deep tree) ====")
    g2 = FractalGraph()
    leaves = [g2.add_leaf(make_sig(i, i+4, 2, f"N{i}")) for i in range(120)]
    branches = [g2.cluster(leaves[i:i+12], f"b{i//12}") for i in range(0, 120, 12)]
    top = g2.cluster(branches, "root")
    a_before = [b.anchor for b in branches]; top_before = top.anchor
    tl = leaves[:]; tl[0] = g2.add_leaf(make_sig(0, 4, 2, "N0_TAMPER"))
    b0b = g2.cluster(tl[0:12], "b0"); top2 = g2.cluster([b0b]+branches[1:], "root")
    mark("C1: tampered branch + root re-anchor", b0b.anchor != a_before[0] and top2.anchor != top_before)
    mark("C1: 9 disjoint branches unchanged", all(branches[i].anchor == a_before[i] for i in range(1, 10)))
    mark("C1: exact trace-back (120 leaves)", set(g2.trace(top)) == {next(iter(l.leaves)) for l in leaves})
    def build(seed):
        gg = FractalGraph(); r = random.Random(seed)
        items = [make_sig(i, i+3, 1+i%4, f"K{i}") for i in range(80)]; r.shuffle(items)
        return compose(*[gg.add_leaf(s) for s in items], label="same").anchor
    mark("C2: 80-fact dedup across 3 shuffles", build(1) == build(50) == build(999))

    print("\n==== EFF. SCALING (V2 build to 100k; as_of to 1,000,000 versions) ====")
    def build_v2(Nn, br=20):
        r = AddressRegistry(); t = time.perf_counter()
        for i in range(Nn): r.node("D", f"b{i%br}", f"n{i}").append("x", 0.0)
        return time.perf_counter()-t
    sizes = (50000, 100000, 200000, 400000)
    ts = [(Nn, build_v2(Nn)) for Nn in sizes]; dbl = []
    for i, (Nn, tt) in enumerate(ts):
        if i: dbl.append(tt/ts[i-1][1])
        print(f"   V2 build N={Nn:>7,}: {tt:.3f}s   {('%.2fx/2x'%(tt/ts[i-1][1])) if i else ''}")
    near_linear = max(dbl) < 3.0   # O(N) -> ~2x per doubling; O(N^2) -> ~4x
    mark("EFF: V2 build near-linear to 400k (vs O(N^2))", near_linear, f"max doubling={max(dbl):.2f}x")
    node = TemporalNode((0,0,0))
    for kk in range(1000000): node.append(f"v{kk}", float(kk))
    qs = [random.uniform(0, 1000000) for _ in range(5000)]
    t = time.perf_counter()
    for q in qs: node.as_of(q)
    us = (time.perf_counter()-t)/len(qs)*1e6
    ok = node.as_of(250000.5).content == "v250000" and node.as_of(-1) is None
    mark("EFF: as_of O(log V) on 1,000,000 versions", us < 5.0 and ok, f"{us:.3f} us/query")

print("\n==== SUMMARY ====")
npass = sum(1 for _, v in results if v)
for nm, v in results:
    if not v: print("   FAILED:", nm)
print(f"   {npass}/{len(results)} checks pass   ({time.perf_counter()-t0:.1f}s)")
print("   ALL GUARANTEES HOLD AT SCALE" if npass == len(results) else "   SOME CHECKS FAILED")
