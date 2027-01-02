#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
export R22_OUTPUT="${R22_OUTPUT:-$(mktemp -d)}"
python r22.py --quick
python controls.py
python group.py
cmp QUICK-DYNAMICS.json "$R22_OUTPUT/DYNAMICS.json"
cmp QUICK-AUDIT.tsv "$R22_OUTPUT/DYNAMICS-AUDIT.tsv"
for f in GATES.json source-lock.json SOURCE-TO-SUPPLY.json SOURCE-DENIAL-CONTROLS.json REACHABILITY-CONTROLS.json LATE-SWITCH-CONTROLS.json GROUP-DYNAMICS.json GROUP-AUDIT.tsv; do cmp "$f" "$R22_OUTPUT/$f"; done
printf '%s\n' '{"exact_files":10,"scope":"15 selected dynamic paths, 8 reachability controls, 15 late controls, 4 grouped trajectories, metadata; timing excluded", "actual_qualified":false}' > "$R22_OUTPUT/SELECTED-REPLAY.json"
echo '10 exact selected replay files'
