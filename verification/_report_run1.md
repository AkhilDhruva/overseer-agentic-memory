# TKG Spine - run report

```
==========================================================================
TKG SPINE - FULL PIPELINE ON RAW TKG FILE
==========================================================================

[ingest] icews14_real.tsv
   facts(rows)=3456  time-bins(cols)=300  relations=136  quads=3845  dropped=0  capped=False

-- Leg A: decomposition-grounded signatures (randomized SVD) --
   [PASS] A: rSVD near-optimal rank-k (Eckart-Young)   ratio=1.0048  (0.48% above optimal; exact only on clean low-rank data)
   signatures built: 3456   latent components used: 8
   [data] component<->relation purity (proxy, no ground-truth labels): 17.7%

[build] 3456 leaves -> 136 relation-concepts -> 1 root anchor eb012aa979d9...

-- Leg B: canonical composition (runs on YOUR concepts) --
   [PASS] B1: order/bracketing-invariant on real leaves   10,000 builds -> 1 anchor
   [PASS] B2: commutative / associative / idempotent   3,000 real triples

-- Leg B (Theorem 2): how much a convex-hull identity would lose on YOUR data --
   [data] over 20,000 random relation-groupings of your facts:
          faithful == global optimum : 100.0%   (must be 100% if engine is faithful)
          hull-identity strictly worse: 58.9%   mean loss 1.192x  max 3.597x
   [PASS] B3: faithful identity is lossless on real data   

-- Leg C: provenance on real concepts --
   [PASS] C1: tamper re-anchors branch + root   
   [PASS] C1: disjoint relation-branches unchanged   
   [PASS] C1: exact trace-back to source facts   
   [PASS] C2: dedup - same facts, different order -> same anchor   

-- Efficiency on a graph your size --
   build 5,000 nodes: 0.066s (76k/s)   as_of (20k versions): 0.919 us/query
   [PASS] EFF: build O(1)/node and as_of O(log V)   

-- Self-similarity metric on real data (EXPLORATORY; the paper's open question) --
   [data] CR_fine (facts by relation)        = 1.03
   [data] CR_coarse (relations renormalized)  = 2.27
   [data] CR_control (labels shuffled)        = 1.00
   [data] box-counting dim of composed occupancy = 0.957  (1.0 = space-filling, <1 = gappy/fractal)
   reading: NO strong self-similarity on this data (honest negative)

==========================================================================
done in 35.8s. Structural guarantees PASS; data numbers are above.
```
