#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export R24_OUTPUT="${R24_OUTPUT:-$(mktemp -d)}"
python r24.py --quick
python controls.py
cmp QUICK-DYNAMICS.json "$R24_OUTPUT/DYNAMICS.json"
cmp QUICK-AUDIT.tsv "$R24_OUTPUT/DYNAMICS-AUDIT.tsv"
cmp QUICK-MODELS.json "$R24_OUTPUT/MODELS.json"
for f in GATES.json source-lock.json SOURCE-TO-SUPPLY.json SOURCE-DENIAL-CONTROLS.json INDEPENDENT-ENUMERATION.json NEGATIVE-CONTROLS.json; do cmp "$f" "$R24_OUTPUT/$f"; done
printf '%s\n' '{"exact_files":9,"scope":"9 selected dynamic paths, 8 enumeration controls, 5 negative controls and locked metadata; timing excluded", "actual_qualified":false}' > "$R24_OUTPUT/SELECTED-REPLAY.json"
echo '9 exact selected replay files'
