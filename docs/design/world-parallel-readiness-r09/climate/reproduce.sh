#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json replay.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python reference.py
python reference_compare.py
for name in zonal_wave heldout_wave; do
 for lev in 2 3 4;do python assess.py 1250000 "$name" "$lev";python assess_refined.py 1250000 "$name" "$lev";done
 python assess.py 6371220 "$name" 4
 python assess_refined.py 6371220 "$name" 4
done
python leakage.py
python summarize.py
sha256sum -c replay.sha256
