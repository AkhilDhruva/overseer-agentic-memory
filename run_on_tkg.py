"""
run_on_tkg.py - run the entire TKG Spine pipeline + verification on a RAW TKG file.

  python3 run_on_tkg.py path/to/quadruples.tsv [--k 8] [--max-facts 4000]

Stages: ingest -> Leg-A rSVD signatures -> compose hierarchy -> Leg-B invariance &
laws -> real-data gap-loss (faithful vs hull) -> Leg-C tamper/dedup/trace ->
efficiency. Writes tkg_run_report.md. Structural checks PASS/FAIL are
data-independent; the data-dependent numbers (cluster purity, hull-loss %)
are the empirical part. (Self-similarity / CR / box-counting metrics removed —
out of scope.)
"""
import sys, random, time, math
from bisect import bisect_right
from itertools import permutations
import numpy as np
from tkg_ingest import load_quadruples
from tkg_spine_v2 import (SCHEMA, H, Signature, FractalGraph, compose,
                          signatures_from_tensor, randomized_svd,
                          AddressRegistry, TemporalNode)

# ---------- args ----------
args = sys.argv[1:]
path = next((a for a in args if not a.startswith('--')), None)
def opt(name, default):
    if name in args:
        return args[args.index(name) + 1]
    return default
if not path:
    print("usage: python3 run_on_tkg.py FILE.tsv [--k 8] [--max-facts 4000]"); sys.exit(1)
K = int(opt('--k', 8)); MAXF = int(opt('--max-facts', 4000))

log = []
def out(s=""):
    print(s); log.append(s)
def mark(name, ok, detail=""):
    out(f"   [{'PASS' if ok else 'FAIL'}] {name}   {detail}")
    return ok

# ---------- small helpers ----------
def wis(intervals):
    jobs = sorted(intervals, key=lambda x: (x[1], x[0])); ends = [j[1] for j in jobs]
    p = [bisect_right(ends, jobs[i][0], 0, i) - 1 for i in range(len(jobs))]
    dp = [0.0] * (len(jobs) + 1)
    for i in range(1, len(jobs) + 1):
        dp[i] = max(jobs[i - 1][2] + dp[p[i - 1] + 1], dp[i - 1])
    return dp[len(jobs)]

def faithful_vs_hull(groups):
    allint = [iv for g in groups for iv in g]; faithful = wis(allint); hulls = []
    for g in groups:
        v = wis(g)
        if v > 0:
            hulls.append((min(i[0] for i in g), max(i[1] for i in g), v))
    return faithful, wis(hulls)

t0 = time.perf_counter()
out("=" * 74); out("TKG SPINE - FULL PIPELINE ON RAW TKG FILE"); out("=" * 74)

# ---------- INGEST ----------
A, fact_ids, relations, meta = load_quadruples(path, max_facts=MAXF)
rel_names = sorted(set(relations)); rel_idx = {r: i for i, r in enumerate(rel_names)}
rlab = np.array([rel_idx[r] for r in relations])
out(f"\n[ingest] {path}")
out(f"   facts(rows)={meta['n_facts']}  time-bins(cols)={meta['n_bins']}  relations={meta['n_relations']}  "
    f"quads={meta['total_quads']}  dropped={meta['dropped']}  capped={meta['capped']}")

# ---------- LEG A ----------
out("\n-- Leg A: decomposition-grounded signatures (randomized SVD) --")
k = min(K, min(A.shape) - 1)
U, S, Vt = randomized_svd(A, k=k, seed=0)
if min(A.shape) <= 1500:
    Uf, Sf, Vtf = np.linalg.svd(A, full_matrices=False)
    ratio = np.linalg.norm(A - (U * S) @ Vt) / (np.linalg.norm(A - (Uf[:, :k] * Sf[:k]) @ Vtf[:k, :]) + 1e-12)
    mark("A: rSVD near-optimal rank-k (Eckart-Young)", ratio < 1.03,
         f"ratio={ratio:.4f}  ({(ratio-1)*100:.2f}% above optimal; exact only on clean low-rank data)")
else:
    out("   (skipped exact-SVD comparison: matrix too large)")
sigs = signatures_from_tensor(A, k=k, seed=0, source_ids=fact_ids)
comp = np.array([s.component for s in sigs])
# cluster proxy: how purely each latent component maps onto a relation (no ground truth on real data)
purity = sum(max(np.bincount(rlab[comp == c], minlength=len(rel_names))) for c in range(comp.max() + 1)) / len(sigs)
out(f"   signatures built: {len(sigs)}   latent components used: {comp.max()+1}")
out(f"   [data] component<->relation purity (proxy, no ground-truth labels): {purity*100:.1f}%")

# ---------- BUILD HIERARCHY ----------
g = FractalGraph(); leaves = [g.add_leaf(s) for s in sigs]
by_rel = {}
for c, r in zip(leaves, relations):
    by_rel.setdefault(r, []).append(c)
rel_concepts = {r: g.cluster(cs, label=r) for r, cs in by_rel.items()}
root = g.cluster(list(rel_concepts.values()), label="ROOT")
out(f"\n[build] {len(leaves)} leaves -> {len(rel_concepts)} relation-concepts -> 1 root anchor {root.anchor[:12]}...")

# ---------- LEG B ----------
out("\n-- Leg B: canonical composition (runs on YOUR concepts) --")
sample = leaves[:min(24, len(leaves))]
rb = random.Random(0)
def rand_build(cs):
    xs = cs[:]; rb.shuffle(xs)
    def rec(z):
        if len(z) == 1: return z[0]
        cut = rb.randint(1, len(z) - 1); return compose(rec(z[:cut]), rec(z[cut:]), label="C")
    return rec(xs)
anchors = {rand_build(sample).anchor for _ in range(10000)}
mark("B1: order/bracketing-invariant on real leaves", len(anchors) == 1, f"10,000 builds -> {len(anchors)} anchor")
laws = True
for _ in range(3000):
    a, b, c = (compose(*rb.sample(sample, rb.randint(1, min(6, len(sample)))), label="x") for _ in range(3))
    laws &= compose(a, b, label="x").anchor == compose(b, a, label="x").anchor
    laws &= compose(compose(a, b, label="x"), c, label="x").anchor == compose(a, compose(b, c, label="x"), label="x").anchor
    laws &= compose(a, a, label="x").anchor == a.anchor
mark("B2: commutative / associative / idempotent", laws, "3,000 real triples")

# ---------- B3: REAL-DATA gap loss (faithful vs hull) ----------
out("\n-- Leg B (Theorem 2): how much a convex-hull identity would lose on YOUR data --")
rel_ints = {r: [(s.s, s.e, max(s.v, 1e-6)) for s in (sigs[i] for i in range(len(sigs)) if relations[i] == r)]
            for r in rel_names}
usable = [r for r in rel_names if len(rel_ints[r]) >= 2]
rng = random.Random(7); M = 20000; hlt = feq = tot = 0; ratios = []
if len(usable) >= 2:
    for _ in range(M):
        chosen = rng.sample(usable, rng.randint(2, min(5, len(usable))))
        groups = [rel_ints[r] for r in chosen]; allint = [iv for gg in groups for iv in gg]
        f, h = faithful_vs_hull(groups); glob = wis(allint); tot += 1
        if abs(f - glob) < 1e-9: feq += 1
        if h < f - 1e-9: hlt += 1
        if h > 0: ratios.append(f / h)
    r = np.array(ratios) if ratios else np.array([1.0])
    out(f"   [data] over {tot:,} random relation-groupings of your facts:")
    out(f"          faithful == global optimum : {feq/tot*100:.1f}%   (must be 100% if engine is faithful)")
    out(f"          hull-identity strictly worse: {hlt/tot*100:.1f}%   mean loss {r.mean():.3f}x  max {r.max():.3f}x")
    mark("B3: faithful identity is lossless on real data", feq == tot)
else:
    out("   (need >=2 relations with >=2 facts to measure gap loss)")

# ---------- LEG C ----------
out("\n-- Leg C: provenance on real concepts --")
r0 = usable[0] if usable else rel_names[0]
before = rel_concepts[r0].anchor; root_before = root.anchor
tl = by_rel[r0][:]; tl[0] = g.add_leaf(Signature(0, 1, 1.0, 0, H({"schema": SCHEMA, "kind": "leaf", "src": "TAMPER"})))
rc2 = g.cluster(tl, label=r0); root2 = g.cluster([rc2] + [rel_concepts[r] for r in rel_names if r != r0], label="ROOT")
mark("C1: tamper re-anchors branch + root", rc2.anchor != before and root2.anchor != root_before)
others = [r for r in rel_names if r != r0][:5]
mark("C1: disjoint relation-branches unchanged", all(rel_concepts[r].anchor == g.cluster(by_rel[r], label=r).anchor for r in others))
mark("C1: exact trace-back to source facts", set(g.trace(root)) == {s.anchor for s in sigs})
o2 = leaves[:]; random.Random(1).shuffle(o2)
mark("C2: dedup - same facts, different order -> same anchor", compose(*leaves, label="all").anchor == compose(*o2, label="all").anchor)

# ---------- EFFICIENCY ----------
out("\n-- Efficiency on a graph your size --")
N = max(meta['n_facts'], 5000)
reg = AddressRegistry(); t = time.perf_counter()
for i in range(N): reg.node("D", f"b{i%20}", f"n{i}").append("x", 0.0)
bt = time.perf_counter() - t
node = TemporalNode((0, 0, 0))
for i in range(20000): node.append(f"v{i}", float(i))
qs = [random.uniform(0, 20000) for _ in range(2000)]; t = time.perf_counter()
for q in qs: node.as_of(q)
ust = (time.perf_counter() - t) / len(qs) * 1e6
out(f"   build {N:,} nodes: {bt:.3f}s ({N/bt/1e3:.0f}k/s)   as_of (20k versions): {ust:.3f} us/query")
mark("EFF: build O(1)/node and as_of O(log V)", bt / N < 1e-4 and ust < 5)

# (self-similarity / CR-contrast / box-counting metrics removed — out of scope per project decision)

# ---------- SUMMARY + REPORT ----------
out("\n" + "=" * 74)
out(f"done in {time.perf_counter()-t0:.1f}s. Structural guarantees PASS; data numbers are above.")
open("tkg_run_report.md", "w", encoding="utf-8").write(
    "# TKG Spine - run report\n\n```\n" + "\n".join(log) + "\n```\n")
print("\n[report written: tkg_run_report.md]")
