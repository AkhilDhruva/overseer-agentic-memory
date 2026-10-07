"""
tkg_scheduling.py
-----------------
Tightened formulation for the "4-variable TKG matrix + Weighted Interval
Scheduling" idea.

This module resolves two problems identified in the original draft:

  (1) W-SEMANTICS.  The original draft let W mean "constraint / category /
      resource / ID / retrieval key" all at once.  These have DIFFERENT
      scheduling semantics and give DIFFERENT optimal answers:

        - Model L (W is a LABEL/KEY):  one shared timeline, overlap ignores W.
          Correct optimum  = single global Weighted Interval Scheduling (WIS),
          O(N log N).

        - Model R (W is a RESOURCE/MACHINE):  intervals on different W never
          conflict.  If every interval is pre-assigned a resource, the problem
          DECOUPLES: run WIS independently per resource and sum.  This is exact
          and also O(N log N) total.  (If intervals may be assigned to any of k
          identical resources it becomes k-track interval scheduling, solvable
          by min-cost flow / DP; on UNRELATED machines it is NP-hard.)

      These are not cosmetic: on the original flagship example Model L gives 28
      and Model R gives 54.

  (2) HIERARCHICAL SUBOPTIMALITY.  Aggregating a group's layer-1 selection into
      a single convex-hull interval  Z = [min S, max E, sum V]  ERASES the idle
      gaps inside the group's schedule -- and those gaps are exactly where
      cross-group intervals fit.  We show the convex-hull aggregation loses, give
      the exactness conditions, and give a gap-preserving reconciliation pass
      that recovers the known failure cases.

References (see accompanying memo):
  - Kleinberg & Tardos, *Algorithm Design*, Ch.6: OPT(j)=max(OPT(j-1), v_j+OPT(p(j))).
  - Interval scheduling on multiple machines: min-cost flow / k-track, O(k M n^2).
"""

from dataclasses import dataclass
from bisect import bisect_right
from collections import defaultdict
from typing import Any


@dataclass(frozen=True)
class Interval4:
    s: float   # start boundary (validity start in interval-based TKG)
    e: float   # end boundary   (validity end)
    v: float   # value / weight / score
    w: Any     # 4th variable -- meaning fixed by the chosen model (label vs resource)
    group: str
    source_id: str


# ----------------------------------------------------------------------------
# Core single-timeline WIS  (Model L)  -- Kleinberg-Tardos, half-open [s,e)
# ----------------------------------------------------------------------------
def wis(intervals, touching_allowed=True):
    """Maximum-weight set of pairwise non-overlapping intervals on ONE timeline."""
    for it in intervals:
        if it.e < it.s:
            raise ValueError(f"{it.source_id}: end<start")
        if it.v < 0:
            raise ValueError(f"{it.source_id}: negative value")

    jobs = sorted(intervals, key=lambda x: (x.e, x.s, x.v, str(x.w), x.source_id))
    n = len(jobs)
    ends = [j.e for j in jobs]
    p = []
    for i, job in enumerate(jobs):
        thr = job.s if touching_allowed else job.s - 1e-12
        p.append(bisect_right(ends, thr, 0, i) - 1)

    dp = [0.0] * (n + 1)
    for i in range(1, n + 1):
        dp[i] = max(jobs[i - 1].v + dp[p[i - 1] + 1], dp[i - 1])

    sel, i = [], n
    while i > 0:
        if jobs[i - 1].v + dp[p[i - 1] + 1] > dp[i - 1]:
            sel.append(jobs[i - 1])
            i = p[i - 1] + 1
        else:
            i -= 1
    sel.reverse()
    return dp[n], sel


# ----------------------------------------------------------------------------
# Model R: W is a resource -> decouple by W, exact and parallelizable
# ----------------------------------------------------------------------------
def per_resource_wis(intervals):
    """Exact when W identifies an independent resource: sum of per-resource WIS."""
    buckets = defaultdict(list)
    for it in intervals:
        buckets[it.w].append(it)
    total, chosen = 0.0, []
    for _, bucket in buckets.items():
        val, sel = wis(bucket)
        total += val
        chosen.extend(sel)
    return total, chosen


# ----------------------------------------------------------------------------
# Original hierarchical method: convex-hull aggregate per group  (the flawed one)
# ----------------------------------------------------------------------------
def hierarchical_convex_hull(intervals):
    """Layer-1 WIS per group, aggregate to [min S, max E, sum V], layer-2 WIS."""
    groups = defaultdict(list)
    for it in intervals:
        groups[it.group].append(it)

    aggregates = []
    for gid, members in groups.items():
        _, sel = wis(members)
        if not sel:
            continue
        aggregates.append(Interval4(
            s=min(x.s for x in sel),
            e=max(x.e for x in sel),
            v=sum(x.v for x in sel),
            w=gid, group="L2", source_id=gid,
        ))
    return wis(aggregates)


# ----------------------------------------------------------------------------
# Repair: gap-preserving reconciliation
# ----------------------------------------------------------------------------
def _wis_excluding(intervals, banned_ids):
    keep = [it for it in intervals if it.source_id not in banned_ids]
    return wis(keep)


def reconcile_gap_preserving(intervals, alternatives_per_group=True):
    """
    Gap-preserving hierarchical reconciliation.

    Instead of collapsing each group to one convex-hull interval, we EXPOSE the
    actual occupancy (the selected sub-intervals, gaps preserved) and -- to undo
    the within-group pruning that the counterexamples exploit -- also the
    occupancy of the group's *second* schedule (best WIS with its top contributor
    removed).  We then run one global WIS over the exposed intervals.

    - Strictly dominates convex-hull aggregation (it can only expose more options).
    - Recovers the known failure cases (sec-6 counterexample -> 198; gap case -> 35).
    - NOT provably global in every instance; the provably-exact method on a shared
      timeline is plain global WIS over raw intervals (see global_optimum()).
    """
    groups = defaultdict(list)
    for it in intervals:
        groups[it.group].append(it)

    exposed = []
    for _, members in groups.items():
        _, best = wis(members)
        exposed.extend(best)
        if alternatives_per_group and best:
            top = max(best, key=lambda x: x.v)            # force an alternative
            _, alt = _wis_excluding(members, {top.source_id})
            exposed.extend(alt)

    # de-duplicate by source_id, then one global pass
    uniq = {it.source_id: it for it in exposed}
    return wis(list(uniq.values()))


def global_optimum(intervals):
    """Provably optimal selection on a shared timeline: global WIS over raw rows."""
    return wis(intervals)


# ----------------------------------------------------------------------------
# Demonstration / self-test
# ----------------------------------------------------------------------------
def _fmt(sel):
    return [(x.source_id, x.s, x.e, x.v) for x in sel]


if __name__ == "__main__":
    flagship = [
        Interval4(1, 3, 5, "capA", "TKG-A", "a1"), Interval4(2, 5, 6, "capA", "TKG-A", "a2"),
        Interval4(3, 7, 5, "capA", "TKG-A", "a3"), Interval4(6, 9, 4, "capA", "TKG-A", "a4"),
        Interval4(1, 4, 7, "capB", "TKG-B", "b1"), Interval4(4, 6, 3, "capB", "TKG-B", "b2"),
        Interval4(5, 8, 6, "capB", "TKG-B", "b3"), Interval4(8, 10, 4, "capB", "TKG-B", "b4"),
        Interval4(2, 6, 8, "capC", "TKG-C", "c1"), Interval4(6, 8, 2, "capC", "TKG-C", "c2"),
        Interval4(8, 11, 6, "capC", "TKG-C", "c3"), Interval4(10, 12, 5, "capD", "TKG-D", "d1"),
        Interval4(12, 14, 6, "capD", "TKG-D", "d2"), Interval4(10, 14, 9, "capD", "TKG-D", "d3"),
    ]

    print("################ W-SEMANTICS FORK (same data, different meaning of W) ################")
    gv, gs = global_optimum(flagship)
    rv, rs = per_resource_wis(flagship)
    hv, _ = hierarchical_convex_hull(flagship)
    print(f"Model L (W=label, one timeline)  global WIS = {gv:>5}   {_fmt(gs)}")
    print(f"Model R (W=resource, decoupled)  sum WIS    = {rv:>5}")
    print(f"Original hierarchical convex-hull           = {hv:>5}")
    print()

    print("################ SUBOPTIMALITY + REPAIR ################")
    ce = [Interval4(0, 100, 100, "A", "G-A", "a1"),
          Interval4(0, 10, 99, "A", "G-A", "a2"),
          Interval4(10, 100, 99, "B", "G-B", "b1")]
    print("sec-6 counterexample:")
    print(f"   convex-hull        = {hierarchical_convex_hull(ce)[0]}")
    print(f"   gap-preserving fix = {reconcile_gap_preserving(ce)[0]}")
    print(f"   global optimum     = {global_optimum(ce)[0]}")

    adv = [Interval4(0, 10, 10, "A", "G-A", "a1"), Interval4(0, 1, 9, "A", "G-A", "a2"),
           Interval4(9, 10, 9, "A", "G-A", "a3"), Interval4(1, 9, 17, "B", "G-B", "b1")]
    print("convex-hull gap case:")
    print(f"   convex-hull        = {hierarchical_convex_hull(adv)[0]}")
    print(f"   gap-preserving fix = {reconcile_gap_preserving(adv)[0]}")
    print(f"   global optimum     = {global_optimum(adv)[0]}")
