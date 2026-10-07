#!/usr/bin/env bash
# One-command reproduction of the verification pass (artifact v1 ae8adce0).
# Usage:  PYTHONHASHSEED=0 bash verification/reproduce.sh
set -e
cd "$(dirname "$0")/.."
export PYTHONHASHSEED=0 PYTHONUTF8=1

echo "### CLEAN ROOM: purge all bytecode so stale .pyc cannot fake a green"
find . -name '*.pyc' -delete 2>/dev/null
find . -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null
echo "### compile gate: engine source MUST compile (catches truncation/syntax breakage)"
python -m py_compile tkg_spine_v2.py && echo "  tkg_spine_v2.py COMPILES" || { echo "  >>> ENGINE DOES NOT COMPILE — stop"; exit 1; }
python -c "import tkg_spine_v2 as t; assert 'tx' in t.Version.__dataclass_fields__, 'engine missing tx axis'; print('  engine is bitemporal (Version has tx)')"

echo "### freeze hash (current artifact; cross-check against VERSIONS.md — v2 = 3a8bfc50)"
sha256sum $(ls -1 *.py | sort) | sha256sum | awk '{print "ARTIFACT_TREE_HASH:", $1}'

echo "### determinism gate (correctness lines must be identical; timing may differ)"
python run_on_tkg.py icews14_real.tsv --k 8 > verification/_repro_run1.txt 2>&1
python run_on_tkg.py icews14_real.tsv --k 8 > verification/_repro_run2.txt 2>&1
grep -vE "build .* nodes|done in" verification/_repro_run1.txt > verification/_a.txt
grep -vE "build .* nodes|done in" verification/_repro_run2.txt > verification/_b.txt
diff verification/_a.txt verification/_b.txt && echo "  determinism: PASS"

echo "### Phase 1 code-to-claim probes"
python verification/phase1_probes.py | tail -2

echo "### Phase 2 property tests"
python -m pytest tests/test_spine_properties.py -q | tail -2

echo "### Phase 2 mutation sanity"
python verification/phase2_mutation_check.py | tail -1

echo "### Phase 5 ablations (-B load-bearing)"
python verification/phase5_ablations.py | tail -1

echo "### headline numbers (this environment)"
grep -E "hull-identity strictly worse|faithful ==|rSVD near-optimal" verification/_repro_run1.txt
echo "DONE."
