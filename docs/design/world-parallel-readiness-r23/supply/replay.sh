#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
export R23_OUTPUT="${R23_OUTPUT:-$(mktemp -d)}"
python r23.py --quick
python controls.py
python convergence.py --quick
cmp QUICK-DYNAMICS.json "$R23_OUTPUT/DYNAMICS.json"
cmp QUICK-AUDIT.tsv "$R23_OUTPUT/DYNAMICS-AUDIT.tsv"
cmp QUICK-CAPACITY.tsv "$R23_OUTPUT/CAPACITY-AUDIT.tsv"
for f in GATES.json source-lock.json SOURCE-TO-SUPPLY.json SOURCE-DENIAL-CONTROLS.json REACHABILITY-AUDIT.tsv NEGATIVE-CONTROLS.json; do cmp "$f" "$R23_OUTPUT/$f"; done
python replay_check.py
