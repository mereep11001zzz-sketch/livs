#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
run(){ local layout=$1 name=$2 input=$3;shift 3;build/livs_w142_r16 --r16 w142-r16/FX01-original.glb "input/$layout.glb" "input/$layout-fixture.tsv" "input/$input.txt" - "evidence/$name" "$@" >/dev/null;}
for n in A-main A-stationary A-expired A-future A-late-nav A-far;do run A-alt78 "$n" "$n-r16" 1 1 1 0 1 0 1;done
run A-alt78 A-static A-static-r16 1 1 1 0 1 1 1
run A-alt78 A-static-proof A-static-proof-r16 1 1 1 0 1 1 1
run B-full-test-room B-other B-r16 1 1 1 0 1 0 1
for spec in "perf-auto-fixed 0 1 1 0 1 1" "perf-full-fixed 0 1 1 0 0 1" "perf-duplicate-fixed 0 1 1 0 1 0" "perf-auto-switch 0 1 1 1 1 1" "perf-duplicate-switch 0 1 1 1 1 0" "perf-auto-continuous 0 1 1 2 1 1" "perf-direct-continuous 0 1 1 2 2 1" "perf-full-continuous 0 1 1 2 0 1" "validate-continuous-two 1 2 1 2 1 1" "validate-style 1 1 1 3 1 1" "validate-low-switch 1 1 0 1 1 1";do
 set -- $spec;run A-alt78 "$1" A-main-r16 "$2" "$3" "$4" "$5" "$6" 0 "$7"
done
for n in A-main A-static A-static-proof A-stationary A-expired A-future A-late-nav A-far;do python verify_los_r16.py "evidence/$n";done
python verify_r16.py
