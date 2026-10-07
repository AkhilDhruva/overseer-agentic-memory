# 06 — Performance & scaling profiling (artifact v2 `3a8bfc50`)

**Task D6.** Verification-by-execution. Reproducible harness: `verification/d6_perf_scaling.py`
(captured log: `verification/_d6_out.txt`). Run from the project root with `PYTHONHASHSEED=0`:

```
PYTHONHASHSEED=0 python verification/d6_perf_scaling.py
```

> **Same-machine-relative numbers only.** All timings are wall-clock `time.perf_counter()` on
> **one** machine and are meaningful only as *shapes* (scaling exponents) and *relative* costs,
> never as portable absolute targets. Stack (from `numpy.show_config()`):
> numpy **2.4.6**, BLAS/LAPACK **scipy-openblas 0.3.31** (OpenBLAS SkylakeX, DYNAMIC_ARCH),
> CPython **3.11.5** (MSC v.1936, AMD64), CPU **Intel64 Family 6 Model 154 Stepping 3**
> (Alder/Raptor Lake mobile), Windows 10.0.26200. The graph/temporal hot paths are pure-Python
> + hashlib + json, so they are BLAS-independent; only Leg A (rSVD) would move with the backend.

Methodology notes:
- Leaf signatures are synthesized directly (`make_sig`) so the build experiment profiles the
  **graph ops** (`add_leaf` + `cluster`), not the rSVD producer (Leg A).
- Exponents are log-log least-squares slopes `p` in `time ≈ c·N^p`, with R². Because OS
  scheduling / GC can spike a single point, each headline exponent is the **median of 3–5
  fresh-interpreter runs**; one-off outliers are called out below.
- Correctness was verified alongside timing (a fast path that is wrong but quick is not a win).

---

## 1. Build scaling — `add_leaf` + `cluster` is linear (≈ O(1) per node)

N ∈ {1k, 2k, 4k, 8k, 16k}; cluster fan-in fixed at 8 (constant per-node work). Representative run:

| N | add_leaf (s) | cluster (s) | total (s) | µs / node |
|---:|---:|---:|---:|---:|
| 1000  | 0.0082 | 0.0058 | 0.0140 | 13.95 |
| 2000  | 0.0165 | 0.0122 | 0.0286 | 14.32 |
| 4000  | 0.0337 | 0.0227 | 0.0564 | 14.10 |
| 8000  | 0.0679 | 0.0477 | 0.1156 | 14.45 |
| 16000 | 0.1431 | 0.0896 | 0.2327 | 14.55 |

**Log-log exponents (median of 5 clean runs):**

| operation | exponent `p` | R² | reading |
|---|---:|---:|---|
| `add_leaf` total | **1.01–1.03** (med 1.02) | ≥0.997 | linear |
| `cluster` total  | **0.98–1.04** (med 1.01) | ≥0.985 | linear |
| **TOTAL build**  | **1.01–1.03 (median ≈ 1.013)** | ≥0.997 | **linear** |

**Verdict: CONFIRMED — total build is linear in N, i.e. amortized ~O(1) per node** (~14.5 µs/node,
flat across a 16× range). This matches the engine's design claims: `add_leaf` is dict insert +
one leaf hash; `cluster` is a fixed-fan-in `compose` (frozenset union of constant size) + one
parent anchor + a `sorted` over the (constant) child set. No O(N) address scan ⇒ no O(N²) build
(the V1 inefficiency this version fixes).

> Outlier note: one run spiked the N=16k point to 25.6 µs/node, pulling that single run's
> exponent to 1.137. Re-running with a fresh interpreter 5× gave 1.007–1.032; the spike was OS/GC
> noise on the largest point, not a super-linear term. Reported headline uses the median.

---

## 2. `as_of` fast path — current belief on in-order data is O(log V)

`TemporalNode` with V ∈ {1k, 5k, 20k, 50k} **in-order, open-ended** appends (`valid_to=∞`,
strictly increasing `valid_from` ⇒ `_monotonic` stays True). 20 000 random `as_of(valid_t)`
queries each (`tx_t` defaults to ∞ ⇒ fast path = `bisect_right` over the sorted `_starts`).

| V | µs / query |
|---:|---:|
| 1000  | 0.34 |
| 5000  | 0.33 |
| 20000 | 0.45 |
| 50000 | 0.62 |

Extended to V = 800 000 to expose the log term above Python call overhead:

| V | µs / query |
|---:|---:|
| 1000   | 0.30 |
| 50000  | 0.58 |
| 200000 | 1.04 |
| 800000 | 1.33 |

- Power-law exponent (median of 3 runs): **p ≈ 0.22–0.29** — strongly sub-linear. A true linear
  scan gives p≈1 (see §3); a logarithmic cost measured over a finite N-range shows up as a small
  positive power-law slope, not exactly 0.
- Better-fitting model: `µs ≈ −0.95 + 0.110·log₂(V)` with **R² ≈ 0.88** — i.e. cost grows with
  **log₂ V**, the bisect signature.
- Flatness: per-query time rises only **~4.5×** while **V grows 800×** (and only ~2× over the
  task's 50× range). Essentially flat.

**Verdict: CONFIRMED — fast-path `as_of` is O(log V), flat-ish vs V.**
Correctness checked: `as_of(q)` returns the version with `valid_from == floor(q)` for probes at
`q ∈ {0, 1, V/2, V−1, V−0.5}` across all V — PASS.

---

## 3. General bitemporal `as_of(valid_t, tx_t)` on out-of-order data — O(V) scan (reported honestly)

This is the **new** general path. Out-of-order `valid_from` (random permutation) **and** bounded
validity (`valid_to = valid_from+10`) both flip `_monotonic` to False, so every query takes the
**linear scan** branch: `for v in self.versions` finding the max-`tx` version whose
`[valid_from, valid_to)` contains `valid_t` and `tx ≤ tx_t`. V ∈ {1k, 5k, 20k, 50k}, 2000 queries
each (fewer, because each query is O(V)).

| V | µs / query |
|---:|---:|
| 1000  | ~29 |
| 5000  | ~148–232 |
| 20000 | ~658–680 |
| 50000 | ~1770–1995 |

- Log-log exponent (median of 3 runs): **p ≈ 1.07–1.09, R² ≈ 0.999** → **O(V), linear scan.**
- Concretely: V grows **50×** (1k→50k), per-query cost grows **~50–66×**. This is **~3 orders of
  magnitude slower per query than the fast path** at V=50k (≈1800 µs vs ≈0.6 µs).

**Verdict: CONFIRMED as O(V) — and this is the honest characterization.** The engine's own
docstring says appends stay O(1) and the general bitemporal point query "is an O(V) scan"; the
measurement matches. Out-of-order / late-arriving / past-valid facts are handled **correctly** (no
corruption) — but the price is a full linear scan per query, **not** O(log V). Correctness of the
scan was verified against an independent brute-force reference: **0 / 5000 mismatches.**

> Practical reading: the cheap O(log V) path applies only to the common pattern (in-order appends,
> open-ended validity, current-belief `tx_t=∞`). Any bounded-validity fact or any out-of-order
> arrival permanently demotes the node to the O(V) scan for **all** subsequent queries
> (`_monotonic` is sticky-False). A history-as-of (`tx_t < ∞`) query is always O(V) even on
> otherwise-monotonic data. This is the main scaling cliff to document for users.

---

## 4. cProfile — hot paths on a representative compose + anchor + trace run

Workload (N=8000): `add_leaf` all leaves → `cluster` into fan-in-8 groups → `compose`
super-clusters (forcing `.anchor`) → root `compose`+`.anchor` → `trace(root)` + 200 `summary()`.
26 376 anchor computations; 422 448 calls; 0.260 s total. Top by cumulative / self time:

| rank | function | calls | tottime (s) | cumtime (s) | note |
|---:|---|---:|---:|---:|---|
| 1 | `Concept.anchor` (`tkg_spine_v2.py:118`) | 26376 | 0.015 | 0.211 | drives everything |
| 2 | `H` (`:52`) | 26376 | 0.017 | 0.187 | sha256 wrapper |
| 3 | `canonical_bytes` (`:48`) | 26376 | 0.014 | 0.150 | the real cost ↓ |
| 4 | `json.dumps` (stdlib) | 26376 | 0.024 | 0.133 | **dominant primitive** |
| 5 | `json.encoder.encode` | 26376 | 0.025 | 0.099 | |
| 6 | **`json.encoder.iterencode`** | 26376 | **0.067** | 0.067 | **#1 self-time** |
| 7 | `add_leaf` (`:147`) | 8000 | 0.012 | 0.145 | |
| 8 | `_hashlib.openssl_sha256` | 26376 | 0.011 | 0.011 | actual hashing is cheap |
| 9 | `hexdigest` | 26376 | 0.010 | 0.010 | |
| 10 | `compose` (`:129`) | 1126 | 0.012 | 0.013 | frozenset unions |

**Named hot paths:**
1. **`Concept.anchor` → `H` → `canonical_bytes` → `json.dumps`** is the spine of all cost. The
   actual SHA-256 (`openssl_sha256` + `hexdigest`) is only ~0.021 s of 0.260 s (~8%).
2. **JSON serialization dominates self-time:** `json.encoder.iterencode` (0.067 s) +
   `encode`/`dumps` (≈0.049 s) ≈ **0.116 s ≈ 45% of total** — the canonicalization, not the hash.
3. `add_leaf` and `compose`/`sorted` are minor; `summary`/`trace` negligible at this scale.

**Optimization lever (informational, not applied):** anchor cost is bound by re-serializing the
full leaf set to JSON on every `.anchor` access (it is a non-cached `@property`). For large or
repeatedly-anchored concepts, a Merkle/child-anchor roll-up or memoizing `.anchor` would cut the
dominant `json.dumps` traffic. Out of scope for this profiling pass.

---

## Summary of measured exponents (headline, median, same-machine-relative)

| experiment | measured exponent | expected | verdict |
|---|---:|---|---|
| Build (`add_leaf`+`cluster`) total vs N | **≈ 1.01** (R²≥0.997) | O(N) total, O(1)/node | **CONFIRMED linear** |
| Fast-path `as_of` (in-order, `tx_t=∞`) vs V | **≈ 0.22–0.29** power-law; `≈0.11·log₂V` | O(log V) | **CONFIRMED, flat-ish** |
| General bitemporal `as_of` (out-of-order) vs V | **≈ 1.08** (R²≈0.999) | O(V) scan | **CONFIRMED O(V)** |

Correctness gates (all PASS): fast-path floor-match probes; general scan vs brute-force 0/5000
mismatches. No REFUTED findings. The one super-linear-looking build run was an isolated OS/GC
spike on the N=16k point and did not reproduce.
