#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export R26_OUTPUT="${R26_OUTPUT:-$(mktemp -d)}"
python r26.py --quick
python controls.py
cmp QUICK-DYNAMICS.json "$R26_OUTPUT/DYNAMICS.json"
cmp QUICK-AUDIT.tsv "$R26_OUTPUT/DYNAMICS-AUDIT.tsv"
cmp QUICK-QP-METRICS.json "$R26_OUTPUT/QP-METRICS.json"
cmp QUICK-QP-FAILURES.json "$R26_OUTPUT/QP-FAILURES.json"
for f in GATES.json source-lock.json SOURCE-TO-SUPPLY.json SOURCE-DENIAL-CONTROLS.json ANALYTIC-CONTROLS.json LATTICE-CONTROLS.json NEGATIVE-CONTROLS.json ROW-ORDER-CONTROL.json; do cmp "$f" "$R26_OUTPUT/$f"; done
printf '%s\n' '{"exact_files":12,"scope":"2 selected trajectories/21 plans, 9 analytic/3 lattice/2 negative/row-order controls, locked metadata; timing excluded","actual_qualified":false}' > "$R26_OUTPUT/SELECTED-REPLAY.json"
echo '12 exact selected replay files'
