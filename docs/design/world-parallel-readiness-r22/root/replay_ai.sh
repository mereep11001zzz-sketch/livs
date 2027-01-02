#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";R="${1:-$P/readback/restored}"
T="$(mktemp -d)";trap 'rm -rf "$T"' EXIT
mkdir "$T/cpu-ai";ln -s "$R/contract" "$T/contract"
cp "$R/cpu-ai/"{*.py,*.cpp,*.h,rebuild.sh} "$T/cpu-ai/"
cd "$T/cpu-ai";bash rebuild.sh .
for f in liblivs_route_r22.a liblivs_route_r22.so;do cmp "$f" "$R/cpu-ai/$f";echo "Recovered exact $f";done
for s in verify_frontier_r22 verify_temporal_r22 verify_task_r22 verify_scheduler verify_clock verify_occurrence verify_binding verify_slot verify_coop verify_sync verify_grasp;do python "$s.py" --lib "$(pwd)/liblivs_route_r22.so" --out "$(pwd)";done
for f in TEST-RESULTS.json KNOWN-REGRESSION.json FRONTIER-CONTROLS.json TEMPORAL-TESTS.json TEMPORAL-CONTROLS.json TASK-TESTS.json TASK-CONTROLS.json SCHEDULER-TESTS.json CLOCK-TESTS.json OCCURRENCE-TESTS.json BINDING-TESTS.json SLOT-TESTS.json COOP-TESTS.json SYNC-TESTS.json GRASP-TESTS.json;do cmp "$f" "$R/cpu-ai/$f";echo "Recovered exact $f";done
for id in calibration heldout-open heldout-blocked heldout-hidden new-session no-consent no-contact withdraw wrong-authority;do
 cmd="$id";case "$id" in calibration|heldout-open|heldout-blocked|heldout-hidden)cmd=main;;esac
 python audit_native.py --directory "../contract/evidence/${id}22" --command "../contract/input/$cmd-r22.txt" --out "NATIVE-$id.json" >/dev/null
 cmp "NATIVE-$id.json" "$R/cpu-ai/NATIVE-$id.json";echo "Recovered exact NATIVE-$id.json"
done
python compare_native.py;cmp NATIVE-MATCHED.json "$R/cpu-ai/NATIVE-MATCHED.json";echo "Recovered exact NATIVE-MATCHED.json"
