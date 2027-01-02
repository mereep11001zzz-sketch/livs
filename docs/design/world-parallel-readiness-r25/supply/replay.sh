#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export R25_OUTPUT="${R25_OUTPUT:-$(mktemp -d)}"
python r25.py --quick
python controls.py
cmp QUICK-DYNAMICS.json "$R25_OUTPUT/DYNAMICS.json"
cmp QUICK-AUDIT.tsv "$R25_OUTPUT/DYNAMICS-AUDIT.tsv"
for f in GATES.json source-lock.json SOURCE-TO-SUPPLY.json SOURCE-DENIAL-CONTROLS.json ANALYTIC-CONTROLS.json NEGATIVE-CONTROLS.json; do cmp "$f" "$R25_OUTPUT/$f"; done
python replay_check.py
