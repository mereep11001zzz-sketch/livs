#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
H="$(pwd)"
O="${1:-$(mktemp -d)}";mkdir -p "$O"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
./rebuild.sh "$O/new"
cmp liblivs_safety_r25.a "$O/new/liblivs_safety_r25.a"
cmp liblivs_safety_r25.so "$O/new/liblivs_safety_r25.so"
python verify_safety.py --lib "$O/new/liblivs_safety_r25.so" --out "$O/new"
cmp SAFETY-TESTS.json "$O/new/SAFETY-TESTS.json"
cd ../../parallel-r24/cpu-ai
./rebuild.sh "$O/prior"
cmp liblivs_route_r24.a "$O/prior/liblivs_route_r24.a"
cmp liblivs_route_r24.so "$O/prior/liblivs_route_r24.so"
for p in verify_*.py; do
 echo "$p"
 if [ "$p" = verify_los.py ];then python "$p" --out "$O/prior";else python "$p" --lib "$O/prior/liblivs_route_r24.so" --out "$O/prior";fi
done
for p in "$O/prior"/*TESTS.json "$O/prior"/TEST-RESULTS.json; do cmp "$p" "$(basename "$p")"; echo "exact $(basename "$p")";done
echo "R25 new and R24 regression byte exact"
