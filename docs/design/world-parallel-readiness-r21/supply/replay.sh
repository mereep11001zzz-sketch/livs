#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
export R21_OUTPUT="${R21_OUTPUT:-$(mktemp -d)}"
python r21.py --quick
python online.py --quick
cmp QUICK-CASES.json "$R21_OUTPUT/RESIDUAL-CASES.json"
cmp QUICK-AUDIT.tsv "$R21_OUTPUT/RESIDUAL-AUDIT.tsv"
for f in GATES.json source-lock.json SOURCE-TO-SUPPLY.json SOURCE-DENIAL-CONTROLS.json; do cmp "$f" "$R21_OUTPUT/$f"; done
python replay_check.py
