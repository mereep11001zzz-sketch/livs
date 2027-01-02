#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
O="${1:-$(mktemp -d)}";mkdir -p "$O"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
./rebuild.sh "$O/new"
cmp liblivs_gate_r26.a "$O/new/liblivs_gate_r26.a"
cmp liblivs_gate_r26.so "$O/new/liblivs_gate_r26.so"
python verify_gate.py --lib "$O/new/liblivs_gate_r26.so" --out "$O/new"
cmp GATE-TESTS.json "$O/new/GATE-TESTS.json"
cd ../../parallel-r25/cpu-ai
./reproduce.sh "$O/old"
echo "R26 new and R25/R24 regression byte exact"
