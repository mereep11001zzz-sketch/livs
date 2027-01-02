#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp";mkdir -p w142-r11 build evidence
cp "$here/build/livs_w142_r12" build/livs_w142_r11
cp -a "$here/input" .
cp "$here/w142-r12/"{test.py,standard.txt,FX01-original.glb} w142-r11
cp "$here/"{verify_combined.py,verify_r07.py,verify_r09.py,verify_r10.py,verify_r11.py,prior_regression.sh,prior_r09_regression.sh,prior_r10_regression.sh} .
bash prior_r10_regression.sh
for spec in "A-alt78 A-provisional 1 1 1 0 1" "A-alt78 A-alt78 1 1 1 0 1" "B-full-test-room B-full-test-room 1 1 1 0 1" "A-alt78 perf-one 0 1 1 0 1" "A-alt78 perf-two 0 2 1 0 1" "A-alt78 perf-low 0 1 0 0 1" "A-alt78 perf-switch 0 1 1 1 1" "A-alt78 perf-continuous 0 1 1 2 1" "A-alt78 perf-full 0 1 1 0 0" "A-alt78 perf-full-switch 0 1 1 1 0" "A-alt78 perf-full-continuous 0 1 1 2 0" "A-alt78 validate-low-switch 1 1 0 1 1";do
 set -- $spec; build/livs_w142_r11 --r11 w142-r11/FX01-original.glb "input/$1.glb" "input/$1-fixture.tsv" "input/$1-r11.txt" - "evidence/$2" "$3" "$4" "$5" "$6" "$7" >/dev/null
done
python verify_r11.py
cp evidence/{w142-regression.json,r07-regression.json,r08-regression.json,r09-results.json,r10-results.json,r11-results.json} "$here/evidence/"
