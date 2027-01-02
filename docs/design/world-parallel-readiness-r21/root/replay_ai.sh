#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";R="${1:-$P/readback/restored}"
T="$(mktemp -d)";trap 'rm -rf "$T"' EXIT
mkdir "$T/cpu-ai";ln -s "$R/contract" "$T/contract"
cp "$R/cpu-ai/"{*.py,*.cpp,*.h,rebuild.sh} "$T/cpu-ai/"
cd "$T/cpu-ai"
bash rebuild.sh .
for f in liblivs_route_r21.a liblivs_route_r21.so;do cmp "$f" "$R/cpu-ai/$f";echo "Recovered exact $f";done
for s in verify_frontier_r21 verify_temporal_r21 verify_task_r21 verify_scheduler verify_clock verify_occurrence verify_binding verify_slot verify_coop verify_sync;do python "$s.py" --lib "$(pwd)/liblivs_route_r21.so" --out "$(pwd)";done
for f in TEST-RESULTS.json KNOWN-REGRESSION.json FRONTIER-CONTROLS.json TEMPORAL-TESTS.json TEMPORAL-CONTROLS.json TASK-TESTS.json TASK-CONTROLS.json SCHEDULER-TESTS.json CLOCK-TESTS.json OCCURRENCE-TESTS.json BINDING-TESTS.json SLOT-TESTS.json COOP-TESTS.json SYNC-TESTS.json;do cmp "$f" "$R/cpu-ai/$f";echo "Recovered exact $f";done
for f in ../contract/input/support-*r21.txt;do
 id=$(basename "$f" -r21.txt)
 python audit_native.py --directory "../contract/evidence/${id}21" --command "$f" --out "NATIVE-$id.json" > /dev/null
 cmp "NATIVE-$id.json" "$R/cpu-ai/NATIVE-$id.json";echo "Recovered exact NATIVE-$id.json"
done
python compare_native.py
cmp NATIVE-MATCHED.json "$R/cpu-ai/NATIVE-MATCHED.json";echo "Recovered exact NATIVE-MATCHED.json"
