#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir -p w142-r09 build evidence
cp "$here/build/livs_w142_r10" build/livs_w142_r09
cp -a "$here/input" .
cp "$here/w142-r10/"{test.py,standard.txt,FX01-original.glb} w142-r09
cp "$here/"{verify_combined.py,verify_r07.py,verify_r09.py,prior_regression.sh} .
bash prior_regression.sh
for n in A-alt78 B-full-test-room;do
 build/livs_w142_r09 --r09 w142-r09/FX01-original.glb "input/$n.glb" "input/$n-fixture.tsv" "input/$n-r09.txt" - "evidence/$n" 0 input/e1/W142-A-decision.tsv input/e1/W142-A-model.json input/e1/W142-A-observation.json input/e1/trust.tsv >/dev/null
done
python verify_r09.py
cp evidence/{w142-regression.json,r07-regression.json,r08-regression.json,r09-results.json} "$here/evidence/"
