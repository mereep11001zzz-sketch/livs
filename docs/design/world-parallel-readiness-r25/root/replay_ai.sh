#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";B="$(realpath "$P/..")";R="${1:-$P/readback/restored}"
T="$(mktemp -d)";trap 'rm -rf "$T"' EXIT
mkdir -p "$T/parallel-r25/cpu-ai";ln -s "$R/contract" "$T/parallel-r25/contract"
ln -s "$B/parallel-r24/readback/restored" "$T/parallel-r24"
cp "$R/cpu-ai/"{*.py,*.cpp,*.h,*.so,*.a,*.json,rebuild.sh,reproduce.sh} "$T/parallel-r25/cpu-ai/"
cd "$T/parallel-r25/cpu-ai";bash reproduce.sh "$T/reproduced"
for f in liblivs_safety_r25.a liblivs_safety_r25.so SAFETY-TESTS.json;do cmp "$T/reproduced/new/$f" "$R/cpu-ai/$f";echo "Recovered exact $f";done
for id in main diagonal protect withdraw no-consent hold-only protect-no-command blocked weak;do
 python audit_native.py --directory "../contract/evidence/${id}25" --command "../contract/input/$id-r25.txt" --out "NATIVE-$id.json"
 cmp "NATIVE-$id.json" "$R/cpu-ai/NATIVE-$id.json";echo "Recovered exact NATIVE-$id.json"
done
python compare_native.py;cmp NATIVE-MATCHED.json "$R/cpu-ai/NATIVE-MATCHED.json";echo "Recovered exact NATIVE-MATCHED.json"
