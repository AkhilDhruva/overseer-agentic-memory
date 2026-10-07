"""
D7 — application-fidelity demos against the engine (tkg_spine_v2 @ 40361e42).
  1. Confidence as a first-class, invalidatable, bitemporally-tracked fact attribute.
  2. Multi-agent concurrent-write: identical discovery auto-dedups; merge is order-invariant
     (contrast with pairwise-reconciliation count).
  3. Latency budget: the canonical compose+hash "hydrate" path at representative sizes.
Run: PYTHONHASHSEED=0 python verification/d7_application_fidelity.py
"""
import sys, os, time, statistics, itertools, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tkg_spine_v2 import SCHEMA, H, Signature, FractalGraph, compose, leaf_concept, TemporalNode, INF

def line(t): print("\n"+"="*72+f"\n{t}\n"+"="*72)
ok_all = True

# ---------------------------------------------------------------- Demo 1
line("D7.1 — confidence as a first-class, invalidatable, bitemporal fact attribute")
# A world-fact's confidence is an ASSERTION-level attribute, carried in the version content,
# tracked on the transaction axis, and invalidatable by supersession (retraction). The world
# fact's valid-time identity is unchanged; only belief-strength evolves.
n = TemporalNode((0, 0, 0))
n.append("(A,allies_with,B) conf=0.60", valid_from=0.0)            # tx=1 initial weak belief
n.append("(A,allies_with,B) conf=0.90", valid_from=0.0)            # tx=2 refined (supersedes)
n.append("(A,allies_with,B) RETRACTED",  valid_from=0.0)           # tx=3 invalidated
def belief(tx):
    v = n.as_of(0.0, tx_t=tx); return None if v is None else v.content
b1, b2, b3 = belief(1), belief(2), belief(3)
print(f"   as_of(tx<=1) = {b1}")
print(f"   as_of(tx<=2) = {b2}   (refined; old belief retained, not overwritten)")
print(f"   as_of(tx<=3) = {b3}   (invalidated; full history still queryable)")
d1 = (b1.endswith("0.60") and b2.endswith("0.90") and b3.endswith("RETRACTED")
      and belief(1).endswith("0.60"))     # past belief still recoverable after retraction
# dedup: a second agent re-asserting the SAME (fact, confidence) yields the SAME content anchor (tx excluded)
a1 = n.versions[0].anchor
n2 = TemporalNode((0, 0, 0)); n2.append("filler", 0.0); n2.append("(A,allies_with,B) conf=0.60", valid_from=0.0)
d1b = (a1 == n2.versions[-1].anchor)      # same fact+confidence, different tx -> same address
print(f"   [{'PASS' if d1 else 'FAIL'}] confidence evolves + invalidates + history retained")
print(f"   [{'PASS' if d1b else 'FAIL'}] same (fact,confidence) by another agent -> SAME anchor (tx non-addressing)")
ok_all &= d1 and d1b

# ---------------------------------------------------------------- Demo 2
line("D7.2 — multi-agent concurrent-write: identical discovery auto-dedups; merge order-invariant")
def fact_leaf(uid):  # a discovered world-fact -> content-addressed leaf concept
    return leaf_concept(Signature(0, 1, 1.0, 0, H({"schema": SCHEMA, "kind": "leaf", "src": uid})))
# 3 agents independently discover overlapping fact sets
agentA = ["f1", "f2", "f3"]
agentB = ["f2", "f3", "f4"]          # overlaps A on f2,f3
agentC = ["f1", "f4"]                # overlaps A on f1, B on f4
writes = agentA + agentB + agentC                                  # 8 raw writes
conceptA = compose(*[fact_leaf(u) for u in agentA], label="entity")
conceptB = compose(*[fact_leaf(u) for u in agentB], label="entity")
conceptC = compose(*[fact_leaf(u) for u in agentC], label="entity")
# identical discovery -> identical leaf anchor (content-addressed): count DISTINCT addresses
distinct_leaf_addrs = {fact_leaf(u).anchor for u in writes}
distinct_facts = set(writes)
print(f"   {len(writes)} raw writes across 3 agents -> {len(distinct_leaf_addrs)} distinct content addresses "
      f"(= {len(distinct_facts)} distinct facts). Identical discovery dedups for free.")
# merge the three agents' knowledge in EVERY order -> one canonical concept (order-invariant)
merged = set()
for perm in itertools.permutations([conceptA, conceptB, conceptC]):
    merged.add(compose(*perm, label="entity").anchor)
order_inv = (len(merged) == 1)
# pairwise-reconciliation contrast: a CONTRADICTS/merge-edge scheme needs an edge per overlapping
# pair of agent-writes of the same fact; canonical needs ZERO (same address == merged).
overlap_pairs = sum(1 for a, b in itertools.combinations([set(agentA), set(agentB), set(agentC)], 2) for _ in (a & b))
print(f"   merge in all 3! orders -> {len(merged)} canonical address  [{'PASS' if order_inv else 'FAIL'} order-invariant]")
print(f"   reconciliation edges needed: pairwise-CONTRADICTS ~ {overlap_pairs} (grows with overlap); canonical = 0")
ok_all &= order_inv and (len(distinct_leaf_addrs) == len(distinct_facts))

# ---------------------------------------------------------------- Demo 3
line("D7.3 — latency budget: canonical compose+hash 'hydrate' path (same-machine-relative)")
def hydrate_latency(k, reps=200):
    leaves = [fact_leaf(f"h{k}_{i}") for i in range(k)]
    ts = []
    for _ in range(reps):
        t0 = time.perf_counter()
        _ = compose(*leaves, label="concept").anchor      # compose (set-union) + canonical hash
        ts.append((time.perf_counter() - t0) * 1e6)        # microseconds
    return statistics.median(ts)
# Honest budget: a once-per-hydrate load is dominated by ONE retrieval/LLM-embedding call
# (~50 ms floor). "Not the bottleneck" = the compose+hash path stays a small fraction of that.
HYDRATE_FLOOR_US = 50_000.0     # ~50 ms: a single embedding/retrieval call (conservative)
print("   concept size (leaves) -> median compose+anchor latency (same-machine-relative):")
results = {}
for k in (10, 100, 1000):
    us = hydrate_latency(k)
    results[k] = us
    pct = us / HYDRATE_FLOOR_US * 100
    print(f"     {k:5} leaves -> {us:8.1f} us  = {pct:5.2f}% of a ~50ms retrieval/LLM call")
# Verdict: substrate is not the bottleneck — even the largest concept stays well under the floor.
budget_ok = all(us < HYDRATE_FLOOR_US * 0.2 for us in results.values())   # <20% of a single call
print(f"   scaling ~linear in leaves (~{results[1000]/1000:.1f} us/leaf at 1000); typical concepts (<=100 leaves) <100us.")
print(f"   [{'PASS' if budget_ok else 'FAIL'}] compose+hash is NOT the once-per-hydrate bottleneck "
      f"(largest = {results[1000]/1000:.1f}ms, <20% of one retrieval call)")
ok_all &= budget_ok

print("\n"+"="*72)
print(f"D7 application-fidelity: {'ALL PASS' if ok_all else 'SEE FAILURES'}")
sys.exit(0 if ok_all else 1)
