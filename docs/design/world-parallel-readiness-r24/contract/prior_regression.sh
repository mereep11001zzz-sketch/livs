#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir -p w142-combined/build build evidence r07/{build,evidence}
cp "$here/build/livs_w142_r09" w142-combined/build/livs_block
cp "$here/build/livs_w142_r09" build/livs_w142_r08
cp "$here/build/livs_w142_r09" r07/build/livs_w142_r07
cp -a "$here/input" .; cp -r input r07/
cp "$here/w142-r09/"{test.py,standard.txt,FX01-original.glb} w142-combined
cp "$here/verify_combined.py" .;cp "$here/verify_r07.py" r07/verify.py
python w142-combined/test.py
for n in A-alt78 B-full-test-room;do
 for k in probes walk;do r07/build/livs_w142_r07 --fixture-registry "r07/input/$n.glb" "r07/input/$n-fixture.tsv" "r07/input/$n-contact-$k.txt" - "r07/evidence/$n-$k" >/dev/null;done
 build/livs_w142_r08 --combined w142-combined/FX01-original.glb "input/$n.glb" "input/$n-fixture.tsv" "input/$n-combined.txt" - "evidence/$n" 0 >/dev/null
done
python r07/verify.py
python verify_combined.py
cp w142-combined/evidence/results.json "$here/evidence/w142-regression.json"
cp r07/evidence/candidate-results.json "$here/evidence/r07-regression.json"
cp evidence/combined-results.json "$here/evidence/r08-regression.json"
