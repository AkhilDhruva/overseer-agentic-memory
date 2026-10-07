# TKG Spine - run report

```
==========================================================================
TKG SPINE - FULL PIPELINE ON RAW TKG FILE
==========================================================================

[ingest] yago11k_interval.tsv
   facts(rows)=20214  time-bins(cols)=300  relations=10  quads=437727  dropped=0  capped=False

-- Leg A: decomposition-grounded signatures (randomized SVD) --
   [PASS] A: rSVD near-optimal rank-k (Eckart-Young)   ratio=1.0000  (0.00% above optimal; exact only on clean low-rank data)
   signatures built: 20214   latent components used: 8
   [data] component<->relation purity (proxy, no ground-truth labels): 38.7%

[build] 20214 leaves -> 10 relation-concepts -> 1 root anchor b10c215434c5...

-- Leg B: canonical composition (runs on YOUR concepts) --
   [PASS] B1: order/bracketing-invariant on real leaves   10,000 builds -> 1 anchor
   [PASS] B2: commutative / associative / idempotent   3,000 real triples

-- Leg B (Theorem 2): how much a convex-hull identity would lose on YOUR data --
   [data] over 20,000 random relation-groupings of your facts:
          faithful == global optimum : 100.0%   (must be 100% if engine is faithful)
          hull-identity strictly worse: 66.3%   mean loss 1.028x  max 1.086x
   [PASS] B3: faithful identity is lossless on real data   

-- Leg C: provenance on real concepts --
   [PASS] C1: tamper re-anchors branch + root   
   [PASS] C1: disjoint relation-branches unchanged   
   [PASS] C1: exact trace-back to source facts   
   [PASS] C2: dedup - same facts, different order -> same anchor   

-- Efficiency on a graph your size --
   build 20,214 nodes: 0.166s (122k/s)   as_of (20k versions): 0.517 us/query
   [PASS] EFF: build O(1)/node and as_of O(log V)   

==========================================================================
done in 294.3s. Structural guarantees PASS; data numbers are above.
```
