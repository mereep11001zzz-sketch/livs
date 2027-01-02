#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";R="${1:-$P/readback/restored}"
T="$(mktemp -d)";trap 'rm -rf "$T"' EXIT
mkdir "$T/cpu-ai";ln -s "$R/contract" "$T/contract"
cp "$R/cpu-ai/"{*.py,*.cpp,*.h,rebuild.sh} "$T/cpu-ai/"
cd "$T/cpu-ai";bash rebuild.sh .
for f in liblivs_route_r23.a liblivs_route_r23.so;do cmp "$f" "$R/cpu-ai/$f";echo "Recovered exact $f";done
for s in verify_frontier_r23 verify_temporal_r23 verify_task_r23 verify_scheduler verify_clock verify_occurrence verify_binding verify_slot verify_coop verify_sync verify_grasp verify_grounded;do python "$s.py" --lib "$(pwd)/liblivs_route_r23.so" --out "$(pwd)";done
python verify_los.py --out "$(pwd)"
for f in GROUNDED-TESTS.json LOS-TESTS.json TEST-RESULTS.json KNOWN-REGRESSION.json FRONTIER-CONTROLS.json TEMPORAL-TESTS.json TEMPORAL-CONTROLS.json TASK-TESTS.json TASK-CONTROLS.json SCHEDULER-TESTS.json CLOCK-TESTS.json OCCURRENCE-TESTS.json BINDING-TESTS.json SLOT-TESTS.json COOP-TESTS.json SYNC-TESTS.json GRASP-TESTS.json;do cmp "$f" "$R/cpu-ai/$f";echo "Recovered exact $f";done
for id in calibration general-open general-blocked grazing-hidden weak-body wide-reach insufficient-cap wrong-authority no-consent new-session withdraw;do
 cmd="$id";case "$id" in general-*|grazing-hidden|weak-body|wide-reach)cmd=main;;esac
 python audit_native.py --directory "../contract/evidence/${id}23" --command "../contract/input/$cmd-r23.txt" --out "NATIVE-$id.json" >/dev/null
 cmp "NATIVE-$id.json" "$R/cpu-ai/NATIVE-$id.json";echo "Recovered exact NATIVE-$id.json"
done
python audit_los.py --input ../contract/input/closed-los-r23.txt --native ../contract/evidence/closed-los.jsonl --out NATIVE-closed-los.json
cmp NATIVE-closed-los.json "$R/cpu-ai/NATIVE-closed-los.json";echo "Recovered exact NATIVE-closed-los.json"
python compare_native.py;cmp NATIVE-MATCHED.json "$R/cpu-ai/NATIVE-MATCHED.json";echo "Recovered exact NATIVE-MATCHED.json"
