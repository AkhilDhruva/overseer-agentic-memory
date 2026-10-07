"""
D6 performance & scaling profiler for tkg_spine_v2.py (artifact v2 3a8bfc50).
Self-contained, read-only against the engine. Run with PYTHONHASHSEED=0.
"""
import time, math, gc, cProfile, pstats, io, sys, os
# allow running from anywhere: engine lives in the project root (parent of verification/)
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
import numpy as np
from tkg_spine_v2 import (SCHEMA, H, Signature, Concept, FractalGraph, compose,
                          leaf_concept, TemporalNode, randomized_svd, signatures_from_tensor)

def loglog_exponent(xs, ys):
    """Fit ys = c * xs^p in log-log; return slope p and intercept, plus R^2."""
    lx = np.log(np.array(xs, float)); ly = np.log(np.array(ys, float))
    A = np.vstack([lx, np.ones_like(lx)]).T
    (p, b), res, *_ = np.linalg.lstsq(A, ly, rcond=None)
    pred = A @ np.array([p, b])
    ss_res = float(np.sum((ly - pred) ** 2))
    ss_tot = float(np.sum((ly - ly.mean()) ** 2))
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else float('nan')
    return float(p), float(b), r2

def make_sig(i):
    """Build a unique leaf Signature without rSVD overhead (we profile graph ops, not Leg A)."""
    anchor = H({"schema": SCHEMA, "kind": "leaf", "src": f"fact{i}",
                "emb": [round((i % 97) * 0.013, 4), round((i % 53) * 0.021, 4)]})
    return Signature(s=float(i % 24), e=float((i % 24) + 1), v=round(1.0 + (i % 7) * 0.1, 6),
                     component=i % 5, anchor=anchor)

# ---------------------------------------------------------------------------
# 1) BUILD SCALING: add_leaf for N leaves, then cluster them into groups.
# ---------------------------------------------------------------------------
def build_scaling():
    Ns = [1000, 2000, 4000, 8000, 16000]
    GROUP = 8          # leaves per cluster (fan-in); fixed so per-node work is constant
    rows = []
    for N in Ns:
        sigs = [make_sig(i) for i in range(N)]
        gc.collect()
        # time add_leaf
        g = FractalGraph()
        t0 = time.perf_counter()
        leaves = [g.add_leaf(s) for s in sigs]
        t1 = time.perf_counter()
        add_t = t1 - t0
        # time cluster: group leaves into N/GROUP clusters of fixed fan-in
        t0 = time.perf_counter()
        clusters = []
        for j in range(0, N, GROUP):
            clusters.append(g.cluster(leaves[j:j+GROUP], label=f"c{j}"))
        t1 = time.perf_counter()
        clus_t = t1 - t0
        total = add_t + clus_t
        rows.append((N, add_t, clus_t, total, total / N * 1e6))
    print("=== BUILD SCALING (add_leaf + cluster, fan-in=%d) ===" % GROUP)
    print(f"{'N':>7} {'add_s':>10} {'cluster_s':>10} {'total_s':>10} {'us/node':>10}")
    for N, a, c, t, us in rows:
        print(f"{N:>7} {a:>10.5f} {c:>10.5f} {t:>10.5f} {us:>10.3f}")
    Ns_ = [r[0] for r in rows]
    p_add, _, r2_add = loglog_exponent(Ns_, [r[1] for r in rows])
    p_clus, _, r2_clus = loglog_exponent(Ns_, [r[2] for r in rows])
    p_tot, _, r2_tot = loglog_exponent(Ns_, [r[3] for r in rows])
    print(f"\nloglog exponent add_leaf : p={p_add:.3f}  R2={r2_add:.4f}")
    print(f"loglog exponent cluster  : p={p_clus:.3f}  R2={r2_clus:.4f}")
    print(f"loglog exponent TOTAL    : p={p_tot:.3f}  R2={r2_tot:.4f}")
    return rows, (p_add, p_clus, p_tot)

# ---------------------------------------------------------------------------
# 2) as_of SCALING (fast path): in-order open-ended appends -> O(log V).
# ---------------------------------------------------------------------------
def asof_fastpath_scaling():
    Vs = [1000, 5000, 20000, 50000]
    NQ = 20000        # queries per V
    rows = []
    for V in Vs:
        node = TemporalNode(address=(0, 0, 0))
        for t in range(V):
            node.append(content=f"v{t}", valid_from=float(t), valid_to=math.inf)
        assert node._monotonic, "fast path expected monotonic"
        rng = np.random.default_rng(0)
        qs = rng.integers(0, V, size=NQ).astype(float)
        gc.collect()
        t0 = time.perf_counter()
        for q in qs:
            node.as_of(float(q))   # tx_t default INF -> fast path
        t1 = time.perf_counter()
        per_q_us = (t1 - t0) / NQ * 1e6
        rows.append((V, per_q_us))
    print("\n=== as_of FAST-PATH SCALING (in-order, current belief, tx_t=INF) ===")
    print(f"{'V':>7} {'us/query':>12}")
    for V, u in rows:
        print(f"{V:>7} {u:>12.4f}")
    Vs_ = [r[0] for r in rows]
    p, _, r2 = loglog_exponent(Vs_, [r[1] for r in rows])
    print(f"\nloglog exponent fast-path as_of : p={p:.3f}  R2={r2:.4f}  (O(log V) => p~0, flat-ish)")
    # also report ratio of slowest/fastest per-query to characterize flatness
    print(f"per-query us range: {rows[0][1]:.4f} (V={Vs_[0]}) -> {rows[-1][1]:.4f} (V={Vs_[-1]}), "
          f"ratio={rows[-1][1]/rows[0][1]:.2f}x while V grows {Vs_[-1]/Vs_[0]:.0f}x")
    return rows, p

# ---------------------------------------------------------------------------
# 3) as_of GENERAL BITEMPORAL (out-of-order data) -> O(V) scan.
# ---------------------------------------------------------------------------
def asof_general_scaling():
    Vs = [1000, 5000, 20000, 50000]
    NQ = 2000         # fewer queries: each is O(V)
    rows = []
    for V in Vs:
        node = TemporalNode(address=(0, 0, 0))
        rng = np.random.default_rng(1)
        # out-of-order valid_from AND bounded validity -> forces _monotonic False -> scan path
        vfs = rng.permutation(V)
        for t in range(V):
            vf = float(vfs[t])
            node.append(content=f"v{t}", valid_from=vf, valid_to=vf + 10.0)
        assert not node._monotonic, "scan path expected (non-monotonic)"
        qs = rng.integers(0, V, size=NQ).astype(float)
        txs = rng.integers(1, V + 1, size=NQ).astype(float)
        gc.collect()
        t0 = time.perf_counter()
        for q, tx in zip(qs, txs):
            node.as_of(float(q), float(tx))   # general bitemporal -> O(V) scan
        t1 = time.perf_counter()
        per_q_us = (t1 - t0) / NQ * 1e6
        rows.append((V, per_q_us))
    print("\n=== as_of GENERAL BITEMPORAL SCALING (out-of-order -> O(V) scan) ===")
    print(f"{'V':>7} {'us/query':>12}")
    for V, u in rows:
        print(f"{V:>7} {u:>12.4f}")
    Vs_ = [r[0] for r in rows]
    p, _, r2 = loglog_exponent(Vs_, [r[1] for r in rows])
    print(f"\nloglog exponent general as_of : p={p:.3f}  R2={r2:.4f}  (O(V) => p~1)")
    return rows, p

# ---------------------------------------------------------------------------
# 4) cProfile on a representative compose + anchor + trace run.
# ---------------------------------------------------------------------------
def profile_representative():
    N = 8000
    GROUP = 8
    sigs = [make_sig(i) for i in range(N)]
    def workload():
        g = FractalGraph()
        leaves = [g.add_leaf(s) for s in sigs]
        clusters = []
        for j in range(0, N, GROUP):
            clusters.append(g.cluster(leaves[j:j+GROUP], label=f"c{j}"))
        # second level: compose clusters into super-clusters (compose + anchor)
        supers = []
        for j in range(0, len(clusters), GROUP):
            sc = compose(*clusters[j:j+GROUP], label=f"s{j}")
            supers.append(sc)
            _ = sc.anchor                 # force anchor computation
        root = compose(*supers, label="root")
        _ = root.anchor
        # trace-back (Leg C) and summaries (Leg B)
        _ = g.trace(root)
        for sc in supers[:50]:
            _ = sc.anchor
        for c in clusters[:200]:
            _ = g.summary(c)
        return root
    pr = cProfile.Profile()
    pr.enable()
    workload()
    pr.disable()
    s = io.StringIO()
    ps = pstats.Stats(pr, stream=s).sort_stats('cumulative')
    ps.print_stats(20)
    print("\n=== cProfile (representative compose+anchor+trace, N=%d) — top by cumulative ===" % N)
    print(s.getvalue())
    s2 = io.StringIO()
    ps2 = pstats.Stats(pr, stream=s2).sort_stats('tottime')
    ps2.print_stats(15)
    print("=== same run — top by tottime (self time) ===")
    print(s2.getvalue())

if __name__ == "__main__":
    print("PYTHONHASHSEED=", __import__('os').environ.get('PYTHONHASHSEED'))
    print("numpy", np.__version__)
    build_scaling()
    asof_fastpath_scaling()
    asof_general_scaling()
    profile_representative()
