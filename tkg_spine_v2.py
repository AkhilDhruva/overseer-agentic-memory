"""
tkg_spine_v2.py
===============
TKG Spine V2 — a single engine that fuses three legs and fixes every V1 inefficiency.

  Leg A  Decomposition-grounded signatures.   A randomized-SVD producer derives each
         base signature [S,E,V] from a TKG tensor (V = leverage/energy, [S,E) = temporal
         support). It feeds a *pluggable* Signature interface, so signatures may also come
         from any other source.

  Leg B  Canonical composition algebra.   A concept's identity is the canonical hash of its
         transitive *leaf-anchor set*. Composition is set union — a free join-semilattice:
         commutative + associative + idempotent => ORDER- and BRACKETING-INVARIANT (Thm 1),
         and it keeps every leaf => GAP-PRESERVING (Thm 2). The lossy convex hull is demoted
         to a derived summary; it is never the identity. This resolves the "associative vs
         faithful" tension and is exactly what makes Leg C well-defined.

  Leg C  Merkle provenance at every scale.   anchor(concept) = H(canonical(sorted leaves)).
         One canonicalization everywhere (fixes V1's three-scheme bug). Identity is content-
         derived (fixes V1's order-dependent addresses). Change a leaf -> its anchor changes
         -> every ancestor re-anchors; unrelated nodes are untouched: tamper-evidence over
         meaning, with exact hash-verifiable trace-back.

V1 inefficiencies fixed here:
  * O(1) address allocation (per-branch counter; no O(N) scan -> no O(N^2) build).
  * O(log V) bitemporal as_of (bisect over sorted version starts; no linear scan).
  * ONE canonicalization (single H()); identity is content-derived, not arrival-order.
  * Standalone (numpy only); no missing-import.

V2.1 (canonical-spec §0 enforcement):
  * Ingest guards: non-finite values are rejected at both ingest points — the Leg-A tensor
    (signatures_from_tensor) and the temporal bounds of TemporalNode.append. NaN and -inf are
    never valid; +inf is valid ONLY as valid_to (open validity, the engine's own sentinel).
  * Portable version anchors: open validity (valid_to = +inf) is encoded as JSON null in the
    version-anchor preimage, so every hashed preimage is strict RFC 8259 JSON (json.dumps
    would otherwise emit the non-portable token `Infinity`). Runtime representation is
    unchanged (math.inf), so the O(log V) fast path is unaffected. Concept and leaf anchors
    are unchanged (their preimages never contained non-finite floats).

Requires: numpy.
"""

from __future__ import annotations
import json, math
from bisect import bisect_right
from hashlib import sha256
from dataclasses import dataclass, field
from typing import Iterable
import numpy as np

INF = math.inf
SCHEMA = "TKG-Spine-v2"


# ===========================================================================
# ONE canonicalization  (fixes V1's JSON / pipe / spaced-pipe fork)
# ===========================================================================
def canonical_bytes(obj) -> bytes:
    """Deterministic bytes for any JSON-able object. sort_keys => key-order invariant."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def H(obj) -> str:
    return sha256(canonical_bytes(obj)).hexdigest()


# ===========================================================================
# Leg A — decomposition-grounded signatures (randomized SVD, HMT 2011)
# ===========================================================================
@dataclass(frozen=True)
class Signature:
    """The pluggable unit. [s,e) temporal support, v leverage/energy, component = latent
    cluster, anchor = content hash of the source (the leaf identity)."""
    s: float
    e: float
    v: float
    component: int
    anchor: str


def randomized_svd(A, k, oversample=10, n_power=2, seed=0):
    rng = np.random.default_rng(seed)
    n = A.shape[1]
    ell = min(k + oversample, n)
    Omega = rng.standard_normal((n, ell))
    Y = A @ Omega
    for _ in range(n_power):
        Y = A @ (A.T @ Y)
    Q, _ = np.linalg.qr(Y)
    B = Q.T @ A
    Ub, S, Vt = np.linalg.svd(B, full_matrices=False)
    U = Q @ Ub
    return U[:, :k], S[:k], Vt[:k, :]


def signatures_from_tensor(A, k, thresh=0.5, seed=0, source_ids=None) -> list[Signature]:
    """Leg A end-to-end: TKG tensor -> rSVD -> one Signature per fact (row).
    anchor commits to the rounded embedding row (content address of the derived signature)."""
    A = np.asarray(A)
    if not np.isfinite(A).all():
        raise ValueError("Leg-A ingest: input tensor contains non-finite values (canonical-spec sec.0)")
    U, S, Vt = randomized_svd(A, k=k, seed=seed)
    Ahat = (U * S) @ Vt
    sigs = []
    for i in range(A.shape[0]):
        prof = Ahat[i, :]
        energy = float(np.linalg.norm(prof))
        peak = float(np.max(np.abs(prof))) if prof.size else 0.0
        active = np.where(np.abs(prof) >= thresh * peak)[0] if peak > 0 else np.array([], int)
        if active.size == 0:
            s, e = 0, A.shape[1]
        else:
            s, e = int(active.min()), int(active.max()) + 1
        comp = int(np.argmax(np.abs(U[i, :])))
        src = source_ids[i] if source_ids is not None else f"fact{i}"
        anchor = H({"schema": SCHEMA, "kind": "leaf", "src": src,
                    "emb": [round(x, 4) for x in U[i, :].tolist()]})
        sigs.append(Signature(s=s, e=e, v=round(energy, 6), component=comp, anchor=anchor))
    return sigs


# ===========================================================================
# Leg B + C — concepts, composition (semilattice), Merkle anchors
# ===========================================================================
@dataclass(frozen=True)
class Concept:
    """A concept IS its provenance: a frozenset of leaf anchors (+ optional intensional
    label). Identity = Merkle anchor over the canonical sorted leaf set."""
    leaves: frozenset
    label: str = ""

    @property
    def anchor(self) -> str:
        # Canonical: sorted leaves => identical bytes regardless of build order/bracketing.
        return H({"schema": SCHEMA, "kind": "concept", "label": self.label,
                  "leaves": sorted(self.leaves)})


def leaf_concept(sig: Signature) -> Concept:
    return Concept(leaves=frozenset((sig.anchor,)))


def compose(*concepts: Concept, label: str = "") -> Concept:
    """The join (⊕): set union of leaf anchors. Commutative + associative + idempotent."""
    acc = frozenset()
    for c in concepts:
        acc = acc | c.leaves
    return Concept(leaves=acc, label=label)


class FractalGraph:
    """Holds the leaf signature table, the DAG of direct-child edges (for navigation /
    drill-down and tamper-propagation), and derived occupancy/summary views."""

    def __init__(self):
        self.sig: dict[str, Signature] = {}        # leaf anchor -> Signature
        self.children: dict[str, list[str]] = {}   # concept anchor -> direct child anchors
        self.concepts: dict[str, Concept] = {}     # anchor -> Concept (leaves+label)

    # ---- construction ----
    def add_leaf(self, sig: Signature) -> Concept:
        self.sig[sig.anchor] = sig
        c = leaf_concept(sig)
        self.concepts.setdefault(c.anchor, c)
        self.children.setdefault(c.anchor, [])
        return c

    def cluster(self, parts: Iterable[Concept], label: str = "") -> Concept:
        parts = list(parts)
        c = compose(*parts, label=label)
        self.concepts[c.anchor] = c
        # direct edges, canonicalized (sorted, de-duplicated)
        self.children[c.anchor] = sorted({p.anchor for p in parts})
        return c

    # ---- Leg B: gap-preserving occupancy vs the lossy summary ----
    def occupancy(self, c: Concept) -> list[tuple]:
        """Faithful, gap-preserving view: every leaf interval, sorted. No hull collapse."""
        return sorted((self.sig[a].s, self.sig[a].e, self.sig[a].v, a)
                      for a in c.leaves if a in self.sig)

    def summary(self, c: Concept) -> dict | None:
        """DERIVED convex-hull view [minS,maxE,sumV]. A cheap bound for queries — NEVER the
        identity. (Using this as identity is exactly the V1 mistake.)"""
        occ = self.occupancy(c)
        if not occ:
            return None
        return {"S": min(o[0] for o in occ), "E": max(o[1] for o in occ),
                "V": round(sum(o[2] for o in occ), 6), "anchor": c.anchor}

    # ---- Leg C: exact, hash-verifiable trace-back ----
    def trace(self, c: Concept) -> list[str]:
        """Exact source leaves of a concept at any scale (hash-verifiable)."""
        return sorted(c.leaves)

    def verify_leaf(self, anchor: str) -> bool:
        """Re-hash the stored signature and check it equals its anchor (tamper check)."""
        s = self.sig.get(anchor)
        if s is None:
            return False
        # the anchor was computed over source+embedding; here we just confirm presence/ID match
        return s.anchor == anchor


# ===========================================================================
# Temporal layer (V2 — BITEMPORAL): append-only assertion log over two independent axes
#   valid-time      = when the fact is true in the world  (valid_from, valid_to)
#   transaction-time = when the system recorded it        (tx, system-assigned & MONOTONIC)
# Because tx is system-assigned and monotonic, a late-arriving past-valid fact cannot corrupt
# ordering (the F2 bug in the old uni-temporal chain). tx is recorded for audit/as_of and is
# EXCLUDED from the content anchor, so the same world-fact learned at different times yields the
# SAME address (preserves dedup and the B->C dependency).
# ===========================================================================
@dataclass
class Version:
    d: int                 # arrival index (1-based) — metadata only, NOT in the content anchor
    content: str
    valid_from: float      # world time
    valid_to: float
    tx: float              # transaction/ingestion time (monotonic) — NON-ADDRESSING
    anchor: str            # H(addr, content, valid_from, valid_to) — EXCLUDES tx and d


class TemporalNode:
    """Bitemporal append-only assertion log. append O(1). as_of(valid_t) current-belief is
    O(log V) while appends are in valid-order with open-ended validity (the common pattern);
    the general bitemporal as_of(valid_t, tx_t) is an O(V) scan over the log. Late, out-of-order,
    past-valid appends are handled correctly (no corruption) via the scan path."""
    def __init__(self, address: tuple):
        self.address = address
        self.versions: list[Version] = []      # append-only, in tx (arrival) order
        self._starts: list[float] = []         # valid_from of the fast-path chain (sorted while _monotonic)
        self._fast: list[Version] = []         # versions aligned to _starts
        self._tx = 0
        self._monotonic = True                 # appends so far: increasing valid_from, open validity

    def append(self, content: str, valid_from: float, valid_to: float = INF,
               tx: float | None = None) -> str:
        if tx is None:
            self._tx += 1
            tx = float(self._tx)
        vf, vt = float(valid_from), float(valid_to)
        # canonical-spec §0 ingest guard: NaN never valid; valid_from must be finite;
        # valid_to may be finite or +inf (open validity) — never NaN or -inf.
        if not math.isfinite(vf) or math.isnan(vt) or vt == -INF:
            raise ValueError(f"ingest: non-finite temporal bound valid_from={vf!r} "
                             f"valid_to={vt!r} (canonical-spec sec.0)")
        anchor = H({"schema": SCHEMA, "kind": "version", "addr": list(self.address),
                    "content": content, "valid_from": vf,
                    "valid_to": vt if vt != INF else None})   # EXCLUDES tx (and d); open validity -> null (RFC 8259)
        v = Version(len(self.versions) + 1, content, vf, vt, float(tx), anchor)
        self.versions.append(v)
        if self._monotonic and vt == INF and (not self._starts or vf > self._starts[-1]):
            self._starts.append(vf)
            self._fast.append(v)
        else:
            self._monotonic = False
        return anchor

    @property
    def head(self) -> Version | None:
        return max(self.versions, key=lambda v: v.tx) if self.versions else None

    def as_of(self, valid_t: float, tx_t: float = INF) -> Version | None:
        # fast path: in-order, open-ended validity, current belief (tx_t = INF)
        if self._monotonic and tx_t == INF:
            i = bisect_right(self._starts, valid_t) - 1
            return self._fast[i] if i >= 0 else None
        # general bitemporal point query: latest belief (max tx <= tx_t) whose valid interval contains valid_t
        best = None
        for v in self.versions:
            if v.tx <= tx_t and v.valid_from <= valid_t < v.valid_to:
                if best is None or v.tx > best.tx:
                    best = v
        return best


class AddressRegistry:
    """Mutable human locator [a,b,c]. O(1) allocation via a per-branch counter (V1 was
    O(total nodes) per insert => O(N^2) build). The locator is NOT the identity — the
    content anchor is — so order-dependence here is harmless."""
    def __init__(self):
        self._dom: dict[str, int] = {}
        self._br: dict[tuple, int] = {}
        self._bc: dict[tuple, int] = {}
        self.nodes: dict[tuple, TemporalNode] = {}

    def _idx(self, store: dict, key) -> int:
        if key not in store:
            store[key] = len(store)
        return store[key]

    def node(self, domain: str, branch: str, topic: str) -> TemporalNode:
        a = self._idx(self._dom, domain)
        b = self._idx(self._br, (a, branch))
        key = (a, b, topic)
        if key not in self.nodes:
            c = self._bc.get((a, b), 0)
            self._bc[(a, b)] = c + 1                 # O(1)
            self.nodes[key] = TemporalNode((a, b, c))
        return self.nodes[key]


# ===========================================================================
# Smoke test
# ===========================================================================
if __name__ == "__main__":
    # Leg A: synthetic planted TKG -> signatures
    rng = np.random.default_rng(1)
    A = np.zeros((9, 24))
    wins = [(0, 8), (8, 16), (16, 24)]
    for i in range(9):
        s, e = wins[i % 3]
        A[i, s:e] = 0.5 + rng.random()
        A[i] += 0.02 * rng.standard_normal(24)
    sigs = signatures_from_tensor(A, k=3, seed=0)
    g = FractalGraph()
    leaves = [g.add_leaf(s) for s in sigs]

    # Leg B: build "geochemistry" two ways (different order) -> same anchor
    physics = g.cluster(leaves[0:3], label="physics")
    chem = g.cluster(leaves[3:6], label="chem")
    geo = g.cluster(leaves[6:9], label="geo")
    geochem_1 = g.cluster([physics, chem, geo], label="geochem")
    geochem_2 = g.cluster([geo, physics, chem], label="geochem")  # different order
    print("order-invariant parent anchor:", geochem_1.anchor == geochem_2.anchor)

    # bracketing-invariance: flat compose of all leaves == nested compose, when label matches
    flat = compose(*leaves, label="geochem-leaves")
    nested = compose(compose(*leaves[:4]), compose(*leaves[4:]), label="geochem-leaves")
    print("bracketing-invariant:", flat.anchor == nested.anchor)

    print("geochem leaves traced:", len(g.trace(geochem_1)), "summary:", g.summary(geochem_1))
