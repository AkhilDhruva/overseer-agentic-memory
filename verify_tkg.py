import json
from dataclasses import dataclass
from bisect import bisect_right
from hashlib import sha256
from collections import defaultdict
from typing import Any

@dataclass(frozen=True)
class Interval4:
    s: float; e: float; v: float; w: Any; group: str; source_id: str

@dataclass
class MatrixRecord:
    matrix_id: str; group_id: str; layer: int
    matrix_rows: list; selected_rows: list; aggregate_row: Any; parent_matrix_ids: list

class TKGMatrixStore:
    def __init__(self): self.records = {}
    def save(self, r): self.records[r.matrix_id] = r
    def retrieve(self, mid): return self.records[mid]
    def all_records(self): return list(self.records.values())

def validate_intervals(its):
    for it in its:
        if it.e < it.s: raise ValueError("end<start")
        if it.v < 0: raise ValueError("neg value")

def canonical_matrix_rows(its):
    rows=[dict(s=i.s,e=i.e,v=i.v,w=str(i.w),group=i.group,source_id=i.source_id) for i in its]
    rows.sort(key=lambda r:(r["s"],r["e"],r["v"],r["w"],r["group"],r["source_id"]))
    return rows

def create_matrix_id(gid, rows, layer, sv="TKG-Interval4-v1"):
    return sha256(json.dumps(dict(schema_version=sv,group_id=gid,layer=layer,rows=rows),
                  sort_keys=True,separators=(",",":")).encode()).hexdigest()

def weighted_interval_scheduling(its, touching_allowed=True):
    validate_intervals(its)
    jobs=sorted(its,key=lambda x:(x.e,x.s,x.v,str(x.w),x.source_id))
    n=len(jobs); ends=[j.e for j in jobs]; p=[]
    for i,job in enumerate(jobs):
        ci=(bisect_right(ends,job.s,0,i)-1) if touching_allowed else (bisect_right(ends,job.s-1e-12,0,i)-1)
        p.append(ci)
    dp=[0.0]*(n+1)
    for i in range(1,n+1):
        cur=jobs[i-1]; dp[i]=max(cur.v+dp[p[i-1]+1], dp[i-1])
    sel=[]; i=n
    while i>0:
        cur=jobs[i-1]
        if cur.v+dp[p[i-1]+1] > dp[i-1]:
            sel.append(cur); i=p[i-1]+1
        else: i-=1
    sel.reverse(); return dp[n], sel

def build_layer_1_records(its, store):
    groups=defaultdict(list)
    for it in its: groups[it.group].append(it)
    aggs=[]
    for gid,gi in groups.items():
        mr=canonical_matrix_rows(gi); mid=create_matrix_id(gid,mr,1)
        bv,sel=weighted_interval_scheduling(gi); sr=canonical_matrix_rows(sel)
        if sel:
            a_s=min(i.s for i in sel); a_e=max(i.e for i in sel); a_v=sum(i.v for i in sel)
            aggs.append(Interval4(a_s,a_e,a_v,mid,"LAYER_1_AGGREGATE",gid)); arow=[a_s,a_e,a_v,mid]
        else: arow=None
        store.save(MatrixRecord(mid,gid,1,mr,sr,arow,[]))
    return aggs

def build_layer_2_record(aggs, store):
    mr=canonical_matrix_rows(aggs); mid=create_matrix_id("COMBINED_TKG_LAYER_2",mr,2)
    bv,sel=weighted_interval_scheduling(aggs); sr=canonical_matrix_rows(sel)
    rec=MatrixRecord(mid,"COMBINED_TKG_LAYER_2",2,mr,sr,
        [min(i.s for i in sel),max(i.e for i in sel),bv,"FINAL"] if sel else None,[i.w for i in sel])
    store.save(rec); return rec,bv

def run_hier(its):
    store=TKGMatrixStore(); aggs=build_layer_1_records(its,store)
    rec,bv=build_layer_2_record(aggs,store); return store,rec,bv

# Scenario 1: the flagship worked example (sections 9-10)
data=[Interval4(1,3,5,"capA","TKG-A","a1"),Interval4(2,5,6,"capA","TKG-A","a2"),
Interval4(3,7,5,"capA","TKG-A","a3"),Interval4(6,9,4,"capA","TKG-A","a4"),
Interval4(1,4,7,"capB","TKG-B","b1"),Interval4(4,6,3,"capB","TKG-B","b2"),
Interval4(5,8,6,"capB","TKG-B","b3"),Interval4(8,10,4,"capB","TKG-B","b4"),
Interval4(2,6,8,"capC","TKG-C","c1"),Interval4(6,8,2,"capC","TKG-C","c2"),
Interval4(8,11,6,"capC","TKG-C","c3"),Interval4(10,12,5,"capD","TKG-D","d1"),
Interval4(12,14,6,"capD","TKG-D","d2"),Interval4(10,14,9,"capD","TKG-D","d3")]
store,final_rec,l2=run_hier(data)
print("=== Scenario 1: flagship example (claims layer2=28) ===")
for gid in ["TKG-A","TKG-B","TKG-C","TKG-D"]:
    for r in store.all_records():
        if r.group_id==gid:
            print(f"  {gid} L1 total={sum(x['v'] for x in r.selected_rows):.0f} -> {[(x['s'],x['e'],x['v']) for x in r.selected_rows]}")
print("  Hierarchical layer-2 value =", l2)
gv,gs=weighted_interval_scheduling(data)
print("  GLOBAL WIS over all 14 raw intervals =", gv, "selected:", [s.source_id for s in gs])

# Scenario 2: section-6 counterexample (claims hier=100, global=198)
print("=== Scenario 2: section-6 counterexample ===")
ce=[Interval4(0,100,100,"A","TKG-A","a1"),Interval4(0,10,99,"A","TKG-A","a2"),Interval4(10,100,99,"B","TKG-B","b1")]
_,_,hv=run_hier(ce); gv,gs=weighted_interval_scheduling(ce)
print("  hierarchical =",hv," | global =",gv, [x.source_id for x in gs])

# Scenario 3: convex-hull aggregation flaw (does min-S/max-E destroy internal gaps?)
print("=== Scenario 3: convex-hull aggregation flaw ===")
adv=[Interval4(0,10,10,"A","TKG-A","a1"),Interval4(0,1,9,"A","TKG-A","a2"),
Interval4(9,10,9,"A","TKG-A","a3"),Interval4(1,9,17,"B","TKG-B","b1")]
_,_,hv2=run_hier(adv); gv2,gs2=weighted_interval_scheduling(adv)
print("  hierarchical =",hv2," | global =",gv2, [x.source_id for x in gs2], "| ratio=",round(gv2/hv2,3))

# Determinism / hashing check
print("=== Hashing: determinism + order-invariance ===")
import random
r1=create_matrix_id("G",canonical_matrix_rows(data),1)
shuf=data[:]; random.shuffle(shuf)
r2=create_matrix_id("G",canonical_matrix_rows(shuf),1)
print("  same data, shuffled input -> same id:", r1==r2)
