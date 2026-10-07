import random
from tkg_scheduling import (Interval4, global_optimum, per_resource_wis,
                            hierarchical_convex_hull, reconcile_gap_preserving)

def rand_instance(rng):
    G = rng.randint(2,4); rows=[]; gid=0
    for g in range(G):
        for j in range(rng.randint(2,5)):
            s = rng.randint(0,10); e = s + rng.randint(1,4)
            rows.append(Interval4(s,e,rng.randint(1,20),f"R{g}",f"G{g}",f"g{g}_{j}_{gid}"))
            gid+=1
    return rows

rng = random.Random(42)
N=30000
max_ch_ratio=1.0; max_gp_ratio=1.0
viol_ch_le_global=0; viol_gp_le_global=0; viol_gp_ge_ch=0; viol_pr_ge_global=0
ch_lt_global=0
for _ in range(N):
    inst = rand_instance(rng)
    g  = global_optimum(inst)[0]
    ch = hierarchical_convex_hull(inst)[0]
    gp = reconcile_gap_preserving(inst)[0]
    pr = per_resource_wis(inst)[0]
    if ch > g + 1e-9: viol_ch_le_global += 1
    if gp > g + 1e-9: viol_gp_le_global += 1
    if gp < ch - 1e-9: viol_gp_ge_ch += 1
    if pr < g - 1e-9: viol_pr_ge_global += 1
    if ch < g - 1e-9: ch_lt_global += 1
    if ch>0: max_ch_ratio = max(max_ch_ratio, g/ch)
    if gp>0: max_gp_ratio = max(max_gp_ratio, g/gp)

print(f"instances tested: {N}")
print(f"invariant convex_hull <= global : violations = {viol_ch_le_global}")
print(f"invariant gap_preserve <= global: violations = {viol_gp_le_global}")
print(f"observed  gap_preserve >= convex: violations = {viol_gp_ge_ch}")
print(f"invariant per_resource >= global: violations = {viol_pr_ge_global}")
print(f"fraction where convex_hull < global (suboptimal): {ch_lt_global/N*100:.1f}%")
print(f"WORST observed global/convex_hull ratio  = {max_ch_ratio:.3f}")
print(f"WORST observed global/gap_preserve ratio = {max_gp_ratio:.3f}")
