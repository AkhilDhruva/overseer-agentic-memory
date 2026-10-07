"""
fetch_expand_yago_wikidata.py — acquire YAGO11k + Wikidata12k (interval TKGs) and
expand them faithfully into the event-quadruple TSV the Spine pipeline ingests.

Source (commit-pinned, immutable raw URLs):
  github.com/soledad921/ATISE @ 711e2136e10b54acbdd7a69ad7822837ce5c44c8
  (the TeRo/ATiSE author's redistribution of the HyTE datasets YAGO11k and Wikidata12k)
Format per line:  head_id \t rel_id \t tail_id \t start \t end
  dates are YYYY-MM-DD with '##' wildcards; '####-##-##' = unknown.

Adapter (documented choices, counted drops — this is the paper's "direct
interval-ingest adapter" at year granularity):
  * take the leading year of start/end (year-level granularity, like HyTE/ATiSE);
  * start unknown  -> DROP (fact cannot be placed on the axis);
  * end unknown    -> OPEN validity: clip to the corpus max known year;
  * end < start    -> DROP (data noise);
  * year < MIN_YEAR (1000 CE) -> DROP (a handful of ancient facts would otherwise
    squeeze the modern era into a few bins and degenerate the measurement);
  * year > HORIZON_CAP (2020) -> start: DROP; end: CLIP to 2020. Both corpora are
    ~2017/18 snapshots; YAGO carries a few noisy future end-years (max seen: 2844)
    which would otherwise become the open-validity horizon and inflate every
    open-ended fact's span by ~800 phantom years;
  * emit one event row (s, r, o, y) per year y in [start, end] inclusive, so each
    fact's time profile is exactly its single contiguous validity interval.

First acquisition: sha256 of every downloaded split is RECORDED below (becomes the
pin for future runs, same discipline as fetch_data.sh / D1).

Run:  python verification/fetch_expand_yago_wikidata.py
"""
import subprocess
import sys
import os
import re
from hashlib import sha256

COMMIT = "711e2136e10b54acbdd7a69ad7822837ce5c44c8"
BASE = f"https://raw.githubusercontent.com/soledad921/ATISE/{COMMIT}"
MIN_YEAR = 1000
HORIZON_CAP = 2020
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

YEAR_RE = re.compile(r"^(-?\d{1,4})")


def fetch(rel, out):
    subprocess.run(["curl", "-fsSL", "--max-time", "300", f"{BASE}/{rel}", "-o", out],
                   check=True)
    h = sha256(open(out, "rb").read()).hexdigest()
    n = sum(1 for _ in open(out, encoding="utf-8", errors="replace"))
    print(f"  fetched {rel}: {n} lines, sha256 {h[:16]}...")
    return h, n


def parse_year(tok):
    if tok.startswith("####"):
        return None
    m = YEAR_RE.match(tok)
    return int(m.group(1)) if m else None


def expand(corpus, splits, out_tsv):
    facts = []            # (s, r, o, y1, y2orNone)
    drops = {"start_unknown": 0, "end_lt_start": 0, "pre_min_year": 0,
             "post_horizon_start": 0, "malformed": 0}
    clipped_ends = 0
    max_known_year = -10**9
    for path in splits:
        for ln in open(path, encoding="utf-8", errors="replace"):
            p = ln.rstrip("\n").split("\t")
            if len(p) < 5:
                drops["malformed"] += 1
                continue
            y1, y2 = parse_year(p[3].strip()), parse_year(p[4].strip())
            if y1 is None:
                drops["start_unknown"] += 1
                continue
            if y1 < MIN_YEAR or (y2 is not None and y2 < MIN_YEAR):
                drops["pre_min_year"] += 1
                continue
            if y1 > HORIZON_CAP:
                drops["post_horizon_start"] += 1
                continue
            if y2 is not None and y2 > HORIZON_CAP:
                y2 = HORIZON_CAP
                clipped_ends += 1
            if y2 is not None and y2 < y1:
                drops["end_lt_start"] += 1
                continue
            facts.append((p[0].strip(), p[1].strip(), p[2].strip(), y1, y2))
            max_known_year = max(max_known_year, y1, y2 if y2 is not None else y1)

    n_rows = 0
    spans = []
    with open(out_tsv, "w", encoding="utf-8", newline="\n") as f:
        for (s, r, o, y1, y2) in facts:
            end = y2 if y2 is not None else max_known_year   # open validity -> horizon
            spans.append(end - y1 + 1)
            for y in range(y1, end + 1):
                f.write(f"{s}\t{r}\t{o}\t{y}\n")
                n_rows += 1
    h = sha256(open(out_tsv, "rb").read()).hexdigest()
    spans.sort()
    print(f"  {corpus}: kept {len(facts)} interval facts -> {n_rows} year-rows "
          f"({out_tsv}, sha256 {h[:16]}...)")
    print(f"    drops: {drops}; ends clipped to {HORIZON_CAP}: {clipped_ends}; "
          f"horizon={max_known_year}; "
          f"span years p50={spans[len(spans)//2]} p95={spans[int(0.95*len(spans))]} max={spans[-1]}")
    return len(facts), n_rows


if __name__ == "__main__":
    os.chdir(ROOT)
    print("YAGO11k (ATISE 'yago'):")
    ysplits = []
    for split in ("train", "valid", "test"):
        out = f"_yago11k_{split}.txt"
        fetch(f"yago/{split}.txt", out)
        ysplits.append(out)
    expand("YAGO11k", ysplits, "yago11k_interval.tsv")

    print("Wikidata12k (ATISE 'wikidata'):")
    wsplits = []
    for split in ("train", "valid", "test"):
        out = f"_wikidata12k_{split}.txt"
        fetch(f"wikidata/{split}.txt", out)
        wsplits.append(out)
    expand("Wikidata12k", wsplits, "wikidata12k_interval.tsv")
    print("DONE.")
