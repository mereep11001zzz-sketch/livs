#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export R27_OUTPUT="${R27_OUTPUT:-$(mktemp -d)}"
python r27.py --quick
python controls.py --quick
python coupling.py
python coalesce.py --controls-only
cmp QUICK-DYNAMICS.json "$R27_OUTPUT/DYNAMICS.json"
cmp QUICK-AUDIT.tsv "$R27_OUTPUT/DYNAMICS-AUDIT.tsv"
cmp QUICK-QP-METRICS.json "$R27_OUTPUT/QP-METRICS.json"
for f in GATES.json source-lock.json SOURCE-TO-SUPPLY.json SOURCE-DENIAL-CONTROLS.json NEGATIVE-CONTROLS.json COUPLED-DISTRICT-CONTROLS.json COALESCE-CONTROLS.json; do cmp "$f" "$R27_OUTPUT/$f"; done
python replay_check.py
