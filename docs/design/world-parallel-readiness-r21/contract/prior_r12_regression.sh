#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp";mkdir -p w142-r12 build evidence
cp "$here/build/livs_w142_r13" build/livs_w142_r12
cp -r "$here/input" .
cp "$here/w142-r13/"{test.py,standard.txt,FX01-original.glb} w142-r12
cp "$here/"{verify_combined.py,verify_r07.py,verify_r09.py,verify_r10.py,verify_r11.py,verify_r12.py,verify_los.py,prior_regression.sh,prior_r09_regression.sh,prior_r10_regression.sh,prior_r11_regression.sh} .
bash prior_r11_regression.sh
for spec in "A-alt78 A-alt78 1 1 1 0 1" "B-full-test-room B-full-test-room 1 1 1 0 1" "A-alt78 perf-auto-fixed 0 1 1 0 1" "A-alt78 perf-full-fixed 0 1 1 0 0" "A-alt78 perf-auto-switch 0 1 1 1 1" "A-alt78 perf-full-switch 0 1 1 1 0" "A-alt78 perf-auto-continuous 0 1 1 2 1" "A-alt78 perf-direct-continuous 0 1 1 2 2" "A-alt78 perf-full-continuous 0 1 1 2 0" "A-alt78 validate-continuous-two 1 2 1 2 1" "A-alt78 validate-style 1 1 1 3 1" "A-alt78 validate-low-switch 1 1 0 1 1";do
 set -- $spec; build/livs_w142_r12 --r12 w142-r12/FX01-original.glb "input/$1.glb" "input/$1-fixture.tsv" "input/$1-r12.txt" - "evidence/$2" "$3" "$4" "$5" "$6" "$7" >/dev/null
done
python verify_los.py
python verify_r12.py
cp evidence/{w142-regression.json,r07-regression.json,r08-regression.json,r09-results.json,r10-results.json,r11-results.json,r12-results.json} "$here/evidence/"
