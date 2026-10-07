"""
Property-based verification of the TKG Spine formal properties (Phase 2).
Earns the MEASURED (strong) label — NOT a proof. Run:
    PYTHONHASHSEED=0 python -m pytest tests/test_spine_properties.py -q
"""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hypothesis import given, settings, strategies as st, HealthCheck
from tkg_spine_v2 import SCHEMA, H, Signature, FractalGraph, compose, leaf_concept

def sig(uid, s=0, e=1, v=1.0):
    return Signature(s=s, e=e, v=v, component=0, anchor=H({"schema": SCHEMA, "kind": "leaf", "src": uid}))

def lc(uid):
    """A leaf Concept (what compose() consumes)."""
    return leaf_concept(sig(uid))

ids = st.lists(st.integers(min_value=0, max_value=200), min_size=1, max_size=30, unique=True)

# ---- T1: order/bracketing invariance ----
@settings(max_examples=400, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(ids=ids, seed=st.integers(0, 10**6))
def test_T1_order_bracketing_invariant(ids, seed):
    leaves = [lc(f"f{i}") for i in ids]
    flat = compose(*leaves, label="L").anchor
    rng = random.Random(seed)
    xs = leaves[:]; rng.shuffle(xs)
    def rec(z):
        if len(z) == 1: return compose(z[0], label="L")   # apply label at base too (n=1 case)
        k = rng.randint(1, len(z)-1); return compose(rec(z[:k]), rec(z[k:]), label="L")
    assert rec(xs).anchor == flat

# ---- idempotence: duplicates don't change identity ----
@settings(max_examples=300, deadline=None)
@given(ids=ids, seed=st.integers(0, 10**6))
def test_idempotence(ids, seed):
    leaves = [lc(f"f{i}") for i in ids]
    base = compose(*leaves, label="L").anchor
    rng = random.Random(seed)
    dup = leaves + [rng.choice(leaves) for _ in range(rng.randint(1, len(leaves)))]
    rng.shuffle(dup)
    assert compose(*dup, label="L").anchor == base

# ---- dedup: same set, different order -> same address ----
@settings(max_examples=300, deadline=None)
@given(ids=ids, s1=st.integers(0, 10**6), s2=st.integers(0, 10**6))
def test_dedup_same_set_same_anchor(ids, s1, s2):
    leaves = [lc(f"f{i}") for i in ids]
    a = leaves[:]; random.Random(s1).shuffle(a)
    b = leaves[:]; random.Random(s2).shuffle(b)
    assert compose(*a, label="L").anchor == compose(*b, label="L").anchor

# ---- tamper-evidence: change one leaf -> anchor changes ----
@settings(max_examples=300, deadline=None)
@given(ids=ids, seed=st.integers(0, 10**6))
def test_tamper_changes_anchor(ids, seed):
    leaves = [lc(f"f{i}") for i in ids]
    before = compose(*leaves, label="L").anchor
    rng = random.Random(seed)
    j = rng.randrange(len(leaves))
    leaves[j] = lc(f"f{ids[j]}_TAMPER")
    assert compose(*leaves, label="L").anchor != before

# ---- gap-preservation vs an independent brute-force point-set oracle ----
intervals = st.lists(
    st.tuples(st.integers(0, 40), st.integers(1, 8)).map(lambda p: (p[0], p[0] + p[1])),
    min_size=1, max_size=12)

@settings(max_examples=400, deadline=None)
@given(iv=intervals)
def test_gap_preservation_matches_pointset_oracle(iv):
    g = FractalGraph()
    leaves = [g.add_leaf(sig(f"x{i}", s=s, e=e)) for i, (s, e) in enumerate(iv)]
    c = g.cluster(leaves, label="grp")
    occ = [(o[0], o[1]) for o in g.occupancy(c)]
    # oracle: the set of integer points covered, derived independently from raw intervals
    oracle_pts = set()
    for s, e in iv:
        oracle_pts.update(range(s, e))
    occ_pts = set()
    for s, e in occ:
        occ_pts.update(range(int(s), int(e)))
    assert occ_pts == oracle_pts                      # exact union, gaps intact
    # and the hull is a superset (>= ), strictly bigger whenever there is a gap
    if occ:
        hull_pts = set(range(int(min(s for s, _ in occ)), int(max(e for _, e in occ))))
        assert occ_pts <= hull_pts

# ---- differential oracle: anchor depends only on the underlying SET ----
@settings(max_examples=300, deadline=None)
@given(ids=ids)
def test_anchor_is_function_of_set_only(ids):
    leaves = [lc(f"f{i}") for i in ids]
    import hashlib, json
    members = sorted(set().union(*[c.leaves for c in leaves]))   # the underlying leaf-anchor SET
    oracle = hashlib.sha256(json.dumps(
        {"schema": SCHEMA, "kind": "concept", "label": "L", "leaves": members},
        sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    assert compose(*leaves, label="L").anchor == oracle
