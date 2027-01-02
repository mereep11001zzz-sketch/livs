#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
run(){ local layout=$1 name=$2 input=$3;shift 3;build/livs_w142_r17 --r17 w142-r17/FX01-original.glb "input/$layout.glb" "input/$layout-fixture.tsv" "input/$input.txt" - "evidence/$name" "$@" >/dev/null;}
for n in A-finish A-strict A-revoke A-late-start;do run A-alt78 "$n" "$n-r17" 1 1 1 0 1 0 2 0 -180 1;done
run A-alt78 A-future A-future-r17 1 1 1 0 1 0 2 1 -180 1
run B-full-test-room B-other B-r17 1 1 1 0 1 0 2 0 -180 1
for spec in "perf-adaptive-fixed 0 1 1 0 1 2 -180 1" "perf-rank-fixed 0 1 1 0 1 1 -180 1" "perf-duplicate-fixed 0 1 1 0 1 0 -180 1" "perf-full-fixed 0 1 1 0 0 2 -180 1" "perf-adaptive-switch 0 1 1 1 1 2 -180 1" "perf-rank-switch 0 1 1 1 1 1 -180 1" "perf-duplicate-switch 0 1 1 1 1 0 -180 1" "perf-adaptive-continuous 0 1 1 2 1 2 -180 1" "validate-continuous-two 1 2 1 2 1 2 -180 1" "validate-style 1 1 1 3 1 2 -180 1" "validate-low-switch 1 1 0 1 1 2 -180 1" "perf-reference-observation 0 1 1 0 1 2 -180 0" "validate-skipped 1 0 1 0 1 2 -180 1" "validate-viewer-venue 1 1 1 0 1 2 120 1";do
 set -- $spec;run A-alt78 "$1" A-finish-r17 "$2" "$3" "$4" "$5" "$6" 0 "$7" 0 "$8" "$9"
done
for n in A-finish A-strict A-revoke A-late-start A-future;do python verify_los_r17.py "evidence/$n";done
python verify_r17.py
