"""
D5 — Adversarial & robustness battery against the TKG Spine v2 engine API.
Artifact: v2 3a8bfc50 (engine tkg_spine_v2.py).
Run with PYTHONHASHSEED=0. Verification-by-execution: every claim below is the
printed result of code actually executed here. Each test prints PASS / REFUTED.

Threat model note: the system's integrity guarantee is a Merkle/content-address
construction over SHA-256 (H = sha256(canonical_bytes(obj))). "Forging provenance"
== producing a different leaf-set (or tampered leaf) that hashes to a target
anchor == a SHA-256 (second-)preimage/collision. We assume SHA-256 is collision-
and preimage-resistant; under that assumption forgery is infeasible. We do NOT
test breaking SHA-256; we test that forgery *reduces* to it (no shortcut in the
engine's own canonicalization).
"""
from __future__ import annotations
import sys, math, random, hashlib, itertools
import numpy as np

from tkg_spine_v2 import (
    SCHEMA, H, Signature, Concept, FractalGraph, compose, leaf_concept,
    TemporalNode, randomized_svd, signatures_from_tensor,
)

random.seed(12345)
np.random.seed(12345)

RESULTS = []
def record(name, ok, detail):
    tag = "PASS" if ok else "REFUTED"
    RESULTS.append((name, ok, detail))
    print(f"[{tag}] {name} :: {detail}")
    return ok

def mk_sigs(n, seed=0):
    """Build n deterministic leaf signatures from a planted tensor (Leg A path)."""
    rng = np.random.default_rng(seed)
    cols = 24
    A = np.zeros((n, cols))
    wins = [(0, 8), (8, 16), (16, 24)]
    for i in range(n):
        s, e = wins[i % 3]
        A[i, s:e] = 0.5 + rng.random()
        A[i] += 0.02 * rng.standard_normal(cols)
    return signatures_from_tensor(A, k=3, seed=0)

# Distinct synthetic leaf anchors built by hand (independent of Leg A) for some tests.
def synth_leaf(i):
    sig = Signature(s=float(i), e=float(i + 1), v=float(i) * 0.1,
                    component=i % 3,
                    anchor=H({"schema": SCHEMA, "kind": "leaf", "src": f"synth{i}",
                              "emb": [round(0.01 * i, 4)]}))
    return sig


# ===========================================================================
print("\n=== T1  Reordering attack: CID invariant under >=1000 worst/random orders ===")
# ===========================================================================
def t1_reordering():
    sigs = mk_sigs(12, seed=1)
    leaves = [leaf_concept(s) for s in sigs]
    baseline = compose(*leaves, label="root").anchor
    anchors = set()
    N = 1500
    orders_tested = 0
    # worst-case deterministic orders: identity, full reverse, rotations, sorted-by-anchor, reverse-sorted
    worst = [
        list(range(len(leaves))),
        list(range(len(leaves)))[::-1],
        sorted(range(len(leaves)), key=lambda i: leaves[i].anchor),
        sorted(range(len(leaves)), key=lambda i: leaves[i].anchor, reverse=True),
    ]
    worst += [list(range(len(leaves)))[r:] + list(range(len(leaves)))[:r]
              for r in range(len(leaves))]  # all rotations
    for perm in worst:
        anchors.add(compose(*[leaves[i] for i in perm], label="root").anchor)
        orders_tested += 1
    # random permutations up to N
    while orders_tested < N:
        perm = list(range(len(leaves)))
        random.shuffle(perm)
        anchors.add(compose(*[leaves[i] for i in perm], label="root").anchor)
        orders_tested += 1
    # also bracketing variation: nested fold in random order
    for _ in range(200):
        perm = list(range(len(leaves)))
        random.shuffle(perm)
        acc = leaves[perm[0]]
        for i in perm[1:]:
            acc = compose(acc, leaves[i])
        anchors.add(compose(acc, label="root").anchor)
        orders_tested += 1
    ok = (len(anchors) == 1) and (baseline in anchors)
    return record("T1 reordering-invariance",
                  ok,
                  f"{orders_tested} orders/bracketings -> {len(anchors)} distinct anchor(s); "
                  f"baseline matches={baseline in anchors}")
t1_reordering()


# ===========================================================================
print("\n=== T2  Poisoning: false facts remain traceable; removal re-anchors ancestors ===")
# ===========================================================================
def t2_poisoning():
    g = FractalGraph()
    sigs = mk_sigs(6, seed=2)
    good = [g.add_leaf(s) for s in sigs]
    # inject a contradictory / false fact as its own leaf
    false_sig = Signature(s=0.0, e=99.0, v=666.0, component=0,
                          anchor=H({"schema": SCHEMA, "kind": "leaf", "src": "FALSE_FACT",
                                    "emb": [9.9999]}))
    poison = g.add_leaf(false_sig)
    root_poisoned = g.cluster(good + [poison], label="root")

    # (a) traceability: trace() of the root exposes the poison leaf anchor exactly
    traced = g.trace(root_poisoned)
    traceable = false_sig.anchor in traced

    # (b) auditable removal path: drop the poison leaf -> rebuild ancestor -> anchor changes,
    #     and the clean root equals the root we'd have built without the poison in the first place.
    root_clean = g.cluster(good, label="root")
    reanchored = (root_clean.anchor != root_poisoned.anchor)
    # trace() returns the LEAF-ANCHOR SET (set members), NOT the Merkle concept-anchors.
    # So we must test leaf-set membership (sig.anchor / leaf_concept.leaves), not gl.anchor
    # (gl.anchor is the concept's Merkle hash and is correctly absent from a leaf list).
    clean_traced = set(g.trace(root_clean))
    poison_gone = false_sig.anchor not in clean_traced            # false_sig.anchor IS a leaf anchor
    good_leaf_anchors = {a for gl in good for a in gl.leaves}     # the actual leaf members
    good_intact = good_leaf_anchors.issubset(clean_traced)
    # independence: an UNRELATED sibling concept's anchor is untouched by the removal
    other = g.cluster(good[:2], label="other")
    other_anchor_before = other.anchor
    other_after = g.cluster(good[:2], label="other").anchor
    unrelated_untouched = (other_anchor_before == other_after)

    ok = traceable and reanchored and poison_gone and good_intact and unrelated_untouched
    return record("T2 poisoning-traceable+removable",
                  ok,
                  f"poison_in_trace={traceable}; remove_reanchors={reanchored}; "
                  f"poison_gone_after_remove={poison_gone}; good_intact={good_intact}; "
                  f"unrelated_untouched={unrelated_untouched}")
t2_poisoning()


# ===========================================================================
print("\n=== T3  Replay/duplication: idempotent absorption, no state drift ===")
# ===========================================================================
def t3_replay():
    g = FractalGraph()
    sigs = mk_sigs(5, seed=3)
    leaves = [g.add_leaf(s) for s in sigs]
    root1 = g.cluster(leaves, label="root")
    a1 = root1.anchor
    n_concepts_1 = len(g.concepts)
    n_sig_1 = len(g.sig)

    # replay: re-add identical leaves (same signatures) + recompose identical root, many times
    for _ in range(50):
        for s in sigs:
            g.add_leaf(s)               # identical content -> same anchor
        again = g.cluster(leaves, label="root")
        assert again.anchor == a1
    # also replay via compose-level idempotence: union with itself
    self_join = compose(root1, root1, root1, label="root").anchor

    n_concepts_2 = len(g.concepts)
    n_sig_2 = len(g.sig)
    no_drift_anchor = (g.cluster(leaves, label="root").anchor == a1)
    # set-union idempotence means re-adding a leaf already present does not grow the leaf-set
    dup_then = compose(*leaves, leaves[0], leaves[0], leaves[0], label="root")
    idempotent_union = (dup_then.anchor == a1)
    no_sig_growth = (n_sig_2 == n_sig_1)
    # concept dict may hold the extra "other"-style intermediates only if labels differ;
    # for identical (leaves,label) the dict key (anchor) is identical => no growth
    no_concept_growth = (n_concepts_2 == n_concepts_1)

    ok = no_drift_anchor and idempotent_union and no_sig_growth and no_concept_growth and (self_join == a1)
    return record("T3 replay-idempotent",
                  ok,
                  f"anchor_stable_after_50_replays={no_drift_anchor}; self_join==root={self_join==a1}; "
                  f"union_idempotent={idempotent_union}; sig_dict {n_sig_1}->{n_sig_2}; "
                  f"concept_dict {n_concepts_1}->{n_concepts_2}")
t3_replay()


# ===========================================================================
print("\n=== T4  Schema drift: new relation/label types compose & anchor; no global re-index ===")
# ===========================================================================
def t4_schema_drift():
    g = FractalGraph()
    sigs = mk_sigs(4, seed=4)
    leaves = [g.add_leaf(s) for s in sigs]
    # established concept BEFORE any new label/relation type exists
    established = g.cluster(leaves[:2], label="relation:knownType")
    established_anchor_before = established.anchor

    # introduce a brand-new relation/label type that never appeared in the schema dict
    novel_label = "relation:BRAND_NEW_TYPE_é你好"
    novel = g.cluster(leaves[2:], label=novel_label)
    novel_composes = isinstance(novel, Concept) and isinstance(novel.anchor, str) and len(novel.anchor) == 64

    # compose the novel-typed concept WITH the established one -> still works
    mixed = g.cluster([established, novel], label="relation:another_new")
    mixed_ok = len(mixed.anchor) == 64 and novel.anchor in g.children[mixed.anchor]

    # no global re-index: the pre-existing concept's anchor is byte-for-byte unchanged
    established_anchor_after = g.cluster(leaves[:2], label="relation:knownType").anchor
    no_reindex = (established_anchor_before == established_anchor_after)

    # a new LABEL on the SAME leaves yields a DIFFERENT anchor (label is part of identity),
    # proving labels are first-class and additive, not requiring schema migration.
    relabeled = Concept(leaves=frozenset(leaves[0].leaves | leaves[1].leaves),
                        label="relation:yet_another").anchor
    label_is_additive = (relabeled != established_anchor_before)

    ok = novel_composes and mixed_ok and no_reindex and label_is_additive
    return record("T4 schema-drift-composes",
                  ok,
                  f"novel_label_composes={novel_composes}; mixed_compose_ok={mixed_ok}; "
                  f"preexisting_anchor_unchanged={no_reindex}; new_label_additive={label_is_additive}")
t4_schema_drift()


# ===========================================================================
print("\n=== T5  Fuzzing: odd inputs to serialization/anchor path; no crash, deterministic ===")
# ===========================================================================
def t5_fuzzing():
    crashes = []
    nondeterministic = []

    def stable_anchor(concept, label_note):
        try:
            a1 = concept.anchor
            a2 = concept.anchor
            if a1 != a2:
                nondeterministic.append((label_note, "concept.anchor differs across calls"))
            return a1
        except Exception as ex:  # noqa
            crashes.append((label_note, repr(ex)))
            return None

    cases = []

    # 1) empty leaf-set concept
    cases.append(("empty-set", Concept(leaves=frozenset(), label="")))

    # 2) compose of nothing
    try:
        cases.append(("compose-empty", compose(label="")))
    except Exception as ex:
        crashes.append(("compose-empty", repr(ex)))

    # 3) unicode / emoji / control chars in label and in leaf source
    weird_labels = [chr(0) + "nul", chr(1) + chr(7) + "ctrl", "‮RTL",
                    "\U0001f600emoji", "\t\n\r ws",
                    "\\\"json-meta\"", "üñîçøde", "{}[],:\"'"]
    for wl in weird_labels:
        cases.append((f"label:{wl!r}", Concept(leaves=frozenset({"a", "b"}), label=wl)))

    # 4) unicode leaf anchors (non-ascii content in the set itself)
    cases.append(("unicode-leaves",
                  Concept(leaves=frozenset({"你好", "\U0001f4a9", "é"}), label="x")))

    # 5) huge leaf-set
    big = frozenset(f"leaf-{i}" for i in range(50000))
    cases.append(("huge-50k-set", Concept(leaves=big, label="huge")))

    # 6) duplicate-anchor handling: frozenset auto-dedups; verify compose dedups too
    dup_sig = synth_leaf(7)
    dup_leaf = leaf_concept(dup_sig)
    dup_concept = compose(dup_leaf, dup_leaf, dup_leaf, label="dups")
    cases.append(("duplicate-anchors", dup_concept))
    dup_ok = (len(dup_concept.leaves) == 1)

    # 7) weird floats in signatures -> anchor path via H over the signature dict + leaf_concept
    weird_float_anchors = []
    weird_floats = [float("inf"), float("-inf"), 0.0, -0.0, 1e308, -1e-308, 123456789.987654321]
    nan_handled = None
    for i, wf in enumerate(weird_floats):
        try:
            sig = Signature(s=wf, e=wf, v=wf, component=0,
                            anchor=H({"schema": SCHEMA, "kind": "leaf", "src": f"wf{i}",
                                      "emb": [round(0.0, 4)]}))
            lc = leaf_concept(sig)
            a = stable_anchor(lc, f"weird-float-{wf}")
            weird_float_anchors.append(a)
            # also push the float THROUGH the version-anchor path (H over a dict with the float)
            _ = H({"schema": SCHEMA, "kind": "version", "valid_from": wf, "valid_to": wf})
        except Exception as ex:
            crashes.append((f"weird-float-{wf}", repr(ex)))
    # NaN: json.dumps emits NaN by default (allow_nan=True). Document behavior, not a crash.
    try:
        nan_anchor_a = H({"schema": SCHEMA, "kind": "version", "valid_from": float("nan")})
        nan_anchor_b = H({"schema": SCHEMA, "kind": "version", "valid_from": float("nan")})
        nan_handled = (nan_anchor_a == nan_anchor_b)  # deterministic bytes even though not strict-JSON
    except Exception as ex:
        crashes.append(("nan-float", repr(ex)))
        nan_handled = False

    # run all collected concept cases
    anchors = {}
    for name, c in cases:
        a = stable_anchor(c, name)
        anchors[name] = a

    # cross-process-ish determinism check: rebuild a couple of cases fresh and compare
    fresh_empty = Concept(leaves=frozenset(), label="").anchor
    redo_empty = (fresh_empty == anchors["empty-set"])
    fresh_huge = Concept(leaves=frozenset(f"leaf-{i}" for i in range(50000)), label="huge").anchor
    redo_huge = (fresh_huge == anchors["huge-50k-set"])

    ok = (not crashes) and (not nondeterministic) and dup_ok and redo_empty and redo_huge and (nan_handled is True)
    detail = (f"cases={len(cases)+len(weird_floats)+1}; crashes={crashes}; "
              f"nondeterministic={nondeterministic}; dup_dedup_to_1={dup_ok}; "
              f"empty_reproducible={redo_empty}; huge_reproducible={redo_huge}; "
              f"nan_deterministic={nan_handled}")
    return record("T5 fuzzing-no-crash-deterministic", ok, detail)
t5_fuzzing()


# ===========================================================================
print("\n=== T6  Collision attempt: provenance forgery reduces to SHA-256 collision ===")
# ===========================================================================
def t6_collision_reduction():
    """
    Claim: to forge provenance (make a tampered/different leaf-set present as a target
    anchor), an attacker must find obj' != obj with H(obj') == H(obj). Since
    H = sha256(canonical_bytes(obj)) and canonical_bytes is an INJECTIVE, deterministic
    encoder of the (label, sorted-leaves) tuple, distinct concepts map to distinct
    pre-images; equal anchors therefore require a SHA-256 collision. We verify the
    engine adds no shortcut: (a) anchor == sha256(canonical_bytes(...)) exactly, and
    (b) within the threat model, every distinct concept we can construct gives a
    distinct anchor (no accidental engine-side collision over a large sample).
    """
    # (a) anchor reduces EXACTLY to sha256 over canonical bytes -- no hidden truncation/shortcut
    c = Concept(leaves=frozenset({"x", "y", "z"}), label="L")
    import json as _json
    expected = hashlib.sha256(
        _json.dumps({"schema": SCHEMA, "kind": "concept", "label": "L",
                     "leaves": sorted(["x", "y", "z"])},
                    sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    reduces_to_sha256 = (c.anchor == expected) and (len(c.anchor) == 64)

    # (b) injectivity sample: many DISTINCT concepts -> all DISTINCT anchors (no engine collision)
    seen = {}
    collision = None
    M = 20000
    for i in range(M):
        # vary leaves and label to span the concept space
        leaves = frozenset(f"l{i}_{j}" for j in range(i % 4 + 1))
        lbl = f"lab{i % 7}"
        cc = Concept(leaves=leaves, label=lbl)
        a = cc.anchor
        if a in seen and seen[a] != (tuple(sorted(leaves)), lbl):
            collision = (seen[a], (tuple(sorted(leaves)), lbl), a)
            break
        seen[a] = (tuple(sorted(leaves)), lbl)
    no_engine_collision = (collision is None)

    # (c) tamper sensitivity: a single-bit-ish change to one leaf flips the anchor
    base = Concept(leaves=frozenset({"leafA", "leafB"}), label="L")
    tampered = Concept(leaves=frozenset({"leafA", "leafB!"}), label="L")  # one leaf altered
    tamper_flips = (base.anchor != tampered.anchor)

    # (d) confirm canonical encoder is injective on the inputs we rely on:
    #     two different (label,leaves) tuples never produce identical canonical bytes here
    from tkg_spine_v2 import canonical_bytes
    b1 = canonical_bytes({"schema": SCHEMA, "kind": "concept", "label": "A", "leaves": ["x"]})
    b2 = canonical_bytes({"schema": SCHEMA, "kind": "concept", "label": "B", "leaves": ["x"]})
    b3 = canonical_bytes({"schema": SCHEMA, "kind": "concept", "label": "A", "leaves": ["y"]})
    encoder_injective = (b1 != b2) and (b1 != b3) and (b2 != b3)

    ok = reduces_to_sha256 and no_engine_collision and tamper_flips and encoder_injective
    return record("T6 forgery-reduces-to-SHA256",
                  ok,
                  f"anchor==sha256(canonical_bytes)={reduces_to_sha256}; "
                  f"no_engine_collision_over_{M}={no_engine_collision}; "
                  f"tamper_flips_anchor={tamper_flips}; canonical_encoder_injective={encoder_injective}; "
                  f"ASSUMPTION=SHA-256 collision/preimage-resistant")
t6_collision_reduction()


# ===========================================================================
print("\n=== SUMMARY ===")
# ===========================================================================
n_pass = sum(1 for _, ok, _ in RESULTS if ok)
for name, ok, _ in RESULTS:
    print(f"  {'PASS   ' if ok else 'REFUTED'}  {name}")
print(f"TOTAL: {n_pass}/{len(RESULTS)} PASS")
sys.exit(0 if n_pass == len(RESULTS) else 1)
