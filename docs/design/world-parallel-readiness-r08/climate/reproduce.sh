#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py DYNAMIC-GATES.json GATES-FROZEN.json replay.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python assess.py 3 1250000
python assess.py 4 1250000
for level in 2 3 4;do python assess_moment.py "$level" 1250000;done
python assess_moment.py 4 6371220
python independent_check.py
python summarize.py
sha256sum -c replay.sha256
