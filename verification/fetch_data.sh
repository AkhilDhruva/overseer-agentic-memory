#!/usr/bin/env bash
# Reproducible acquisition of the full ICEWS14 + GDELT TKG corpora used in D1.
# Pinned to an exact commit so the raw URLs are immutable. Verifies sha256 after download.
# Usage:  bash verification/fetch_data.sh
set -euo pipefail
cd "$(dirname "$0")/.."

# --- pinned source ---------------------------------------------------------
REPO="BorealisAI/de-simple"
COMMIT="b06c5b00b41d29015507c44b5253fc43def3996d"     # HEAD of master, 2026-06-29
BASE="https://raw.githubusercontent.com/${REPO}/${COMMIT}/datasets"
# License of the redistribution: CC BY-NC-SA 4.0 (NON-COMMERCIAL). Underlying data:
#   ICEWS  — Boschee et al., "ICEWS Coded Event Data", Harvard Dataverse (research use).
#   GDELT  — The GDELT Project, gdeltproject.org (numeric-ID TKG subset, 500 ents / 20 rels).
# Use for research/verification only; commercial use must clear the original sources' terms.

# expected sha256 (first 16 hex) of each raw split — download is rejected on mismatch
declare -A WANT=(
  [icews14/train.txt]=a6c7922dcbe406b3 [icews14/valid.txt]=23dfa5cd6f3bb542 [icews14/test.txt]=50d53602409a3dba
  [gdelt/train.txt]=b327b0988ffb1771  [gdelt/valid.txt]=237b630eec6ce64e  [gdelt/test.txt]=247e56665859eb27
)
fetch () {  # $1 = relpath, $2 = out
  curl -fsSL --max-time 300 "${BASE}/$1" -o "$2"
  got=$(sha256sum "$2" | cut -c1-16)
  [ "$got" = "${WANT[$1]}" ] || { echo "HASH MISMATCH on $1: got $got want ${WANT[$1]}" >&2; exit 1; }
  echo "  ok $1  ($(wc -l < "$2") lines, sha256 $got…)"
}

echo "ICEWS14:"
fetch icews14/train.txt /tmp/ic14_train.txt
fetch icews14/valid.txt /tmp/ic14_valid.txt
fetch icews14/test.txt  /tmp/ic14_test.txt
cat /tmp/ic14_train.txt /tmp/ic14_valid.txt /tmp/ic14_test.txt > icews14_full.tsv
echo "  -> icews14_full.tsv  ($(wc -l < icews14_full.tsv) quads, sha256 $(sha256sum icews14_full.tsv | cut -c1-16)…)  [expect 90730 / f67d5d04507dfb65]"

echo "GDELT:"
fetch gdelt/train.txt /tmp/gd_train.txt
fetch gdelt/valid.txt /tmp/gd_valid.txt
fetch gdelt/test.txt  /tmp/gd_test.txt
cat /tmp/gd_train.txt /tmp/gd_valid.txt /tmp/gd_test.txt > gdelt_full.tsv
echo "  -> gdelt_full.tsv    ($(wc -l < gdelt_full.tsv) quads, sha256 $(sha256sum gdelt_full.tsv | cut -c1-16)…)  [expect 3419604 / 534e1443a7046694]"
echo "DONE."
