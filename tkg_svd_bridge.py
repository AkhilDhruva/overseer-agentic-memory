"""
tkg_svd_bridge.py
-----------------
Bridges the LINEAR-ALGEBRA half (matrix decomposition) to the SCHEDULING half
(Weighted Interval Scheduling), so the project's two halves are finally one
pipeline:

    TKG tensor  --randomized SVD-->  embeddings
                --derive-->          [S, E, V, W] interval rows
                --WIS-->             max-value non-overlapping facts
                --W anchor-->        content-addressed pointer to the source

The randomized SVD implemented here is exactly the algorithm in the uploaded
figure (Halko, Martinsson & Tropp 2011, "Finding Structure with Randomness"):

    Y = A @ Omega           # random projection,  m x k
    Q, _ = qr(Y)            # economic QR -> orthonormal range basis
    B = Q.T @ A             # k x n  small matrix
    Ub, S, Vt = svd(B)      # deterministic SVD of the small matrix
    U = Q @ Ub              # recover left singular vectors of A

The 4 variables are then DERIVED from the decomposition (not hand-set):
    V_i = energy of fact i in the rank-k reconstruction   (importance/leverage)
    [S_i, E_i) = temporal support of fact i's reconstruction (interval EMERGES)
    W_i = (dominant latent component, content hash of the embedding row)
          -- the "anchor that points at the immediate source".

Requires: numpy.  Pure-numpy WIS is included so this file is standalone.
"""

import numpy as np
from bisect import bisect_right
from hashlib import sha256


# ---------------------------------------------------------------------------
# 1. Randomized SVD  -- the uploaded figure, verbatim (with optional power iters)
# ---------------------------------------------------------------------------
def randomized_svd(A, k, oversample=10, n_power=0, seed=0):
    rng = np.random.default_rng(seed)
    n = A.shape[1]
    ell = min(k + oversample, n)
    Omega = rng.standard_normal((n, ell))
    Y = A @ Omega                              # range sketch
    for _ in range(n_power):                   # power iterations sharpen the basis
        Y = A @ (A.T @ Y)
    Q, _ = np.linalg.qr(Y)                      # economic QR
    B = Q.T @ A                                 # small k x n
    Ub, S, Vt = np.linalg.svd(B, full_matrices=False)
    U = Q @ Ub                                  # recover left singular vectors
    return U[:, :k], S[:k], Vt[:k, :]


# ---------------------------------------------------------------------------
# 2. Derive the 4-variable interval rows from the decomposition
# ---------------------------------------------------------------------------
def derive_interval4(A, U, S, Vt, thresh=0.5):
    """
    Returns list of dicts [{s,e,v,w_component,w_hash,fact}] -- one per fact (row).
    The interval [s,e) is the temporal support of the rank-k reconstruction.
    """
    Ahat = (U * S) @ Vt                         # rank-k reconstruction, m x n
    rows = []
    for i in range(A.shape[0]):
        prof = Ahat[i, :]
        energy = float(np.linalg.norm(prof))    # V = importance of fact i
        peak = np.max(np.abs(prof))
        active = np.where(np.abs(prof) >= thresh * peak)[0] if peak > 0 else np.array([], int)
        if active.size == 0:
            s, e = 0, A.shape[1]
        else:
            s, e = int(active.min()), int(active.max()) + 1     # half-open [s,e)
        comp = int(np.argmax(np.abs(U[i, :])))  # dominant latent component (cluster anchor)
        # content-addressed key for provenance: stable hash of the rounded embedding row
        h = sha256(np.round(U[i, :], 4).tobytes()).hexdigest()[:8]
        rows.append(dict(s=s, e=e, v=round(energy, 4),
                         w_component=comp, w_hash=h, fact=i))
    return rows


# ---------------------------------------------------------------------------
# 3. WIS over the derived rows (single timeline; group by w_component for Model R)
# ---------------------------------------------------------------------------
def wis_rows(rows):
    jobs = sorted(rows, key=lambda r: (r["e"], r["s"], r["v"], r["fact"]))
    ends = [r["e"] for r in jobs]
    p = [bisect_right(ends, jobs[i]["s"], 0, i) - 1 for i in range(len(jobs))]
    dp = [0.0] * (len(jobs) + 1)
    for i in range(1, len(jobs) + 1):
        dp[i] = max(jobs[i - 1]["v"] + dp[p[i - 1] + 1], dp[i - 1])
    sel, i = [], len(jobs)
    while i > 0:
        if jobs[i - 1]["v"] + dp[p[i - 1] + 1] > dp[i - 1]:
            sel.append(jobs[i - 1]); i = p[i - 1] + 1
        else:
            i -= 1
    return dp[len(jobs)], list(reversed(sel))


# ---------------------------------------------------------------------------
# 4. Synthetic TKG with PLANTED temporal-cluster structure (ground truth)
# ---------------------------------------------------------------------------
def make_synthetic_tkg(n_facts=30, n_times=24, k_true=3, seed=1):
    rng = np.random.default_rng(seed)
    windows = [(0, 8), (8, 16), (16, 24)][:k_true]      # non-overlapping time windows
    A = np.zeros((n_facts, n_times))
    planted = []
    for i in range(n_facts):
        c = i % k_true
        s, e = windows[c]
        amp = 0.5 + rng.random()                         # varying amplitude -> varying V
        profile = np.zeros(n_times)
        profile[s:e] = amp
        A[i] = profile + 0.02 * rng.standard_normal(n_times)   # small noise
        planted.append(dict(fact=i, cluster=c, window=(s, e), amp=round(amp, 3)))
    return A, planted, windows


def _cluster_recovery(planted, rows, k_true):
    """Best-permutation accuracy between derived w_component and planted cluster."""
    from itertools import permutations
    true = np.array([p["cluster"] for p in planted])
    pred = np.array([r["w_component"] for r in rows])
    best = 0.0
    for perm in permutations(range(k_true)):
        mapped = np.array([perm[c] for c in pred])
        best = max(best, float(np.mean(mapped == true)))
    return best


# ---------------------------------------------------------------------------
# 5. Demo
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    A, planted, windows = make_synthetic_tkg()
    k = 3

    # randomized SVD vs full SVD: validate the HMT implementation
    U, S, Vt = randomized_svd(A, k=k, n_power=2, seed=0)
    Uf, Sf, Vtf = np.linalg.svd(A, full_matrices=False)
    err_rsvd = np.linalg.norm(A - (U * S) @ Vt)
    err_best = np.linalg.norm(A - (Uf[:, :k] * Sf[:k]) @ Vtf[:k, :])
    print("################ randomized SVD vs optimal rank-k (Eckart-Young) ################")
    print(f"   randomized-SVD reconstruction error = {err_rsvd:.4f}")
    print(f"   optimal rank-{k} error (full SVD)     = {err_best:.4f}")
    print(f"   ratio (1.0 = optimal)                = {err_rsvd / err_best:.4f}")

    rows = derive_interval4(A, U, S, Vt)
    acc = _cluster_recovery(planted, rows, k)
    print("\n################ [S,E,V,W] DERIVED FROM THE DECOMPOSITION ################")
    print(f"   cluster recovery accuracy (W-anchor vs planted) = {acc*100:.1f}%")
    print("   sample derived rows  (fact: [S,E)  V=energy  W=(component,hash) | planted window):")
    for r in rows[:6]:
        pw = planted[r["fact"]]["window"]
        print(f"     fact {r['fact']:>2}: [{r['s']:>2},{r['e']:>2})  V={r['v']:.3f}  "
              f"W=(c{r['w_component']},{r['w_hash']}) | planted {pw}")

    val, sel = wis_rows(rows)
    print("\n################ WIS over derived rows (max-value non-overlapping facts) ################")
    print(f"   selected total value = {val:.3f}")
    for r in sel:
        print(f"     pick fact {r['fact']:>2}  [{r['s']:>2},{r['e']:>2})  V={r['v']:.3f}  "
              f"-> anchor points to source fact {r['fact']} via hash {r['w_hash']}")
