#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";R="${1:-$P/readback/restored}"
T="$(mktemp -d)";trap 'rm -rf "$T"' EXIT
mkdir "$T/cpu-ai";ln -s "$R/contract" "$T/contract"
cp "$R/cpu-ai/"{*.py,*.cpp,*.h,rebuild.sh} "$T/cpu-ai/"
cd "$T/cpu-ai";bash rebuild.sh .
for f in liblivs_route_r24.a liblivs_route_r24.so;do cmp "$f" "$R/cpu-ai/$f";echo "Recovered exact $f";done
for s in verify_frontier_r24 verify_temporal_r24 verify_task_r24 verify_scheduler verify_clock verify_occurrence verify_binding verify_slot verify_coop verify_sync verify_grasp verify_grounded verify_carry verify_carry_oracle;do python "$s.py" --lib "$(pwd)/liblivs_route_r24.so" --out "$(pwd)";done
python verify_los.py --out "$(pwd)"
for f in GROUNDED-TESTS.json LOS-TESTS.json TEST-RESULTS.json KNOWN-REGRESSION.json FRONTIER-CONTROLS.json TEMPORAL-TESTS.json TEMPORAL-CONTROLS.json TASK-TESTS.json TASK-CONTROLS.json SCHEDULER-TESTS.json CLOCK-TESTS.json OCCURRENCE-TESTS.json BINDING-TESTS.json SLOT-TESTS.json COOP-TESTS.json SYNC-TESTS.json GRASP-TESTS.json CARRY-TESTS.json CARRY-ORACLE-TESTS.json;do cmp "$f" "$R/cpu-ai/$f";echo "Recovered exact $f";done
for id in main hold-only interrupt withdraw no-consent wrong-authority blocked weak new-session diagonal;do
 cmd="$id";case "$id" in weak|diagonal)cmd=main;;esac
 if [[ -f ../contract/input/$id-r24.txt ]];then cmd="$id";fi
 python audit_native.py --directory "../contract/evidence/${id}24" --command "../contract/input/$cmd-r24.txt" --out "NATIVE-$id.json" >/dev/null
 cmp "NATIVE-$id.json" "$R/cpu-ai/NATIVE-$id.json";echo "Recovered exact NATIVE-$id.json"
done
python compare_native.py;cmp NATIVE-MATCHED.json "$R/cpu-ai/NATIVE-MATCHED.json";echo "Recovered exact NATIVE-MATCHED.json"
