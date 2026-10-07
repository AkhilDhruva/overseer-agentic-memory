"""
tkg_ingest.py - turn a raw TKG file of quadruples (subject, relation, object, time)
into the fact x time matrix the Spine's Leg-A decomposition consumes.

Accepts TSV / CSV / whitespace; auto-detects delimiter and header; parses ISO dates,
years, or integer/float timestamps. Rows of the matrix are unique (s,r,o) facts;
columns are time bins; a cell counts occurrences of that fact in that bin.
"""
import re
import numpy as np
from collections import defaultdict

def _detect_delim(sample):
    for d in ['\t', ',', '|', ';']:
        if d in sample:
            return d
    return None  # split on whitespace

def parse_time(tok):
    tok = tok.strip().strip('"')
    m = re.match(r'^(\d{4})-(\d{1,2})-(\d{1,2})', tok)      # ISO date -> monotone ordinal
    if m:
        y, mo, da = map(int, m.groups()); return y * 372 + (mo - 1) * 31 + (da - 1)
    m = re.match(r'^(\d{4})-(\d{1,2})$', tok)               # YYYY-MM
    if m:
        y, mo = map(int, m.groups()); return y * 12 + (mo - 1)
    if re.match(r'^-?\d+$', tok):
        return int(tok)
    try:
        return float(tok)
    except ValueError:
        return None

def load_quadruples(path, max_facts=4000, max_time_bins=300, cols=(0, 1, 2, 3), has_header=None):
    lines = open(path, encoding='utf-8', errors='replace').read().splitlines()
    lines = [ln for ln in lines if ln.strip() and not ln.lstrip().startswith('#')]
    if not lines:
        raise ValueError("empty file")
    delim = _detect_delim(lines[0])
    split = (lambda ln: ln.split(delim)) if delim else (lambda ln: ln.split())
    si, ri, oi, ti = cols
    first = split(lines[0])
    if has_header is None:
        has_header = (len(first) <= max(cols)) or (parse_time(first[ti]) is None)
    rows = lines[1:] if has_header else lines

    facts = defaultdict(list)     # (s,r,o) -> [times]
    relation_of = {}
    dropped = 0
    for ln in rows:
        p = split(ln)
        if len(p) <= max(cols):
            dropped += 1; continue
        t = parse_time(p[ti])
        if t is None:
            dropped += 1; continue
        key = (p[si].strip(), p[ri].strip(), p[oi].strip())
        facts[key].append(t); relation_of[key] = key[1]
    if not facts:
        raise ValueError("no parseable quadruples found (check --cols / delimiter)")

    items = sorted(facts.items(), key=lambda kv: -len(kv[1]))      # keep most-active facts
    capped = max_facts and len(items) > max_facts
    if capped:
        items = items[:max_facts]

    all_t = sorted({t for _, ts in items for t in ts})
    tmin, tmax = all_t[0], all_t[-1]
    span = (tmax - tmin) or 1
    nbins = min(max_time_bins, max(8, len(all_t)))
    binof = lambda t: min(max(int((t - tmin) / span * (nbins - 1)), 0), nbins - 1)

    A = np.zeros((len(items), nbins))
    fact_ids, relations = [], []
    for i, (key, ts) in enumerate(items):
        for t in ts:
            A[i, binof(t)] += 1.0
        fact_ids.append("|".join(key)); relations.append(relation_of[key])

    meta = dict(n_facts=len(items), n_bins=nbins, t_min=tmin, t_max=tmax,
                n_relations=len(set(relations)), total_quads=sum(len(ts) for _, ts in items),
                dropped=dropped, capped=bool(capped))
    return A, fact_ids, relations, meta
