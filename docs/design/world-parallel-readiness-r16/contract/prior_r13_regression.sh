#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp";mkdir -p w142-r13 build evidence
cp "$here/build/livs_w142_r14" build/livs_w142_r13
cp -r "$here/input" .
cp "$here/w142-r14/"{test.py,standard.txt,FX01-original.glb} w142-r13
cp "$here/"{verify_combined.py,verify_r07.py,verify_r09.py,verify_r10.py,verify_r11.py,verify_r12.py,verify_r13.py,verify_los.py,verify_los_r13.py,prior_regression.sh,prior_r09_regression.sh,prior_r10_regression.sh,prior_r11_regression.sh,prior_r12_regression.sh} .
bash prior_r12_regression.sh
for spec in "A-alt78 A-alt78 A-alt78-r13 1 1 1 0 1" "A-alt78 A-stationary A-stationary-r13 1 1 1 0 1" "A-alt78 hidden-moving A-hidden-moving-r13 0 0 1 0 1" "A-alt78 hidden-stationary A-hidden-stationary-r13 0 0 1 0 1" "A-alt78 unknown-block A-unknown-block-r13 0 0 1 0 1" "B-full-test-room B-full-test-room B-full-test-room-r13 1 1 1 0 1";do
 set -- $spec; build/livs_w142_r13 --r13 w142-r13/FX01-original.glb "input/$1.glb" "input/$1-fixture.tsv" "input/$3.txt" - "evidence/$2" "$4" "$5" "$6" "$7" "$8" >/dev/null
done
# R13 default historical-negative re-audit, source and actual previous bytes kept
# from already independently rebuilt R13 historical executable.
cp -r "$here/legacy-evidence/initial-260-no-scan" evidence/
for spec in "perf-auto-fixed 0 1 1 0 1" "perf-full-fixed 0 1 1 0 0" "perf-auto-switch 0 1 1 1 1" "perf-full-switch 0 1 1 1 0" "perf-auto-continuous 0 1 1 2 1" "perf-direct-continuous 0 1 1 2 2" "perf-full-continuous 0 1 1 2 0" "validate-continuous-two 1 2 1 2 1" "validate-style 1 1 1 3 1" "validate-low-switch 1 1 0 1 1";do
 set -- $spec; build/livs_w142_r13 --r13 w142-r13/FX01-original.glb input/A-alt78.glb input/A-alt78-fixture.tsv input/A-alt78-r13.txt - "evidence/$1" "$2" "$3" "$4" "$5" "$6" >/dev/null
done
for n in A-alt78 A-stationary hidden-moving hidden-stationary unknown-block initial-260-no-scan;do python verify_los_r13.py "evidence/$n";done
python verify_r13.py
cp evidence/{w142-regression.json,r07-regression.json,r08-regression.json,r09-results.json,r10-results.json,r11-results.json,r12-results.json,r13-results.json} "$here/evidence/"
