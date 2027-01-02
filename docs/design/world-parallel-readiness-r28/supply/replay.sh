#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export R28_OUTPUT="${R28_OUTPUT:-$(mktemp -d)}"
python r28.py --quick
python controls.py
python exclusive.py
python horizon_negative.py
python independent_ref.py
python leases.py
cmp QUICK-DYNAMICS.json "$R28_OUTPUT/DYNAMICS.json"
cmp QUICK-AUDIT.tsv "$R28_OUTPUT/DYNAMICS-AUDIT.tsv"
cmp QUICK-QP-METRICS.json "$R28_OUTPUT/QP-METRICS.json"
cmp QUICK-REJECTED-RUNS.json "$R28_OUTPUT/REJECTED-RUNS.json"
for f in GATES.json source-lock.json SOURCE-TO-SUPPLY.json SOURCE-DENIAL-CONTROLS.json EVENT-REGISTRY-AUDIT.json LEASE-STATE-CONTROLS.json LEASE-STATE-CONTROL-LOG.json RECEIVING-NEGATIVE-CONTROLS.json EXCLUSIVE-SUPPORT-CONTROLS.json EXCLUSIVE-SUPPORT-LOG.json HORIZON-EXTENSION-NEGATIVE.json INDEPENDENT-RESERVATION-ENUMERATION.json; do cmp "$f" "$R28_OUTPUT/$f"; done
python replay_check.py
