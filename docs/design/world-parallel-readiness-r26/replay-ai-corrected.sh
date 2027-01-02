#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")" && pwd)";B="$(realpath "$P/..")";R="${1:-$P/readback/restored}"
T="$(mktemp -d)";trap 'rm -rf "$T"' EXIT
mkdir -p "$T/parallel-r26"
cp -a "$R/cpu-ai" "$T/parallel-r26/"
ln -s "$R/engine" "$T/parallel-r26/engine"
ln -s "$B/parallel-r25/readback/restored" "$T/parallel-r25"
ln -s "$B/parallel-r24/readback/restored" "$T/parallel-r24"
cd "$T/parallel-r26/cpu-ai"
bash reproduce.sh "$T/reproduced"
for f in liblivs_gate_r26.a liblivs_gate_r26.so GATE-TESTS.json;do cmp "$T/reproduced/new/$f" "$R/cpu-ai/$f";echo "Recovered exact $f";done
for id in main diagonal protect early-recontact withdraw no-consent hold-only protect-no-command blocked weak strict-onset;do
 input_id="$id"; if [ "$id" = strict-onset ];then input_id=main;fi
 python audit_native.py --directory "../engine/evidence/${id}26" --command "../engine/input/$input_id-r26.txt" --out "NATIVE-$id.json"
 cmp "NATIVE-$id.json" "$R/cpu-ai/NATIVE-$id.json";echo "Recovered exact NATIVE-$id.json"
done
python compare_native.py;cmp NATIVE-MATCHED.json "$R/cpu-ai/NATIVE-MATCHED.json";echo "Recovered exact NATIVE-MATCHED.json"
