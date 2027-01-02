#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
run(){ local layout=$1 name=$2 input=$3;shift 3;build/livs_w142_r18 --r18 w142-r18/FX01-original.glb "input/$layout.glb" "input/$layout-fixture.tsv" "input/$input.txt" - "evidence/$name" "$@" >/dev/null;}
run A-alt78 A-main A-main-r18 1 1 1 0 1 0 2
run A-alt78 A-incidental A-incidental-r18 1 1 1 0 1 0 2
run A-alt78 A-blocked-staging A-main-initial750-r18 0 0 1 0 1 0 2
run B-full-test-room B-other B-r18 1 1 1 0 1 0 2
for spec in "perf-adaptive-fixed 0 1 1 0 1 2" "perf-rank-fixed 0 1 1 0 1 1" "perf-duplicate-fixed 0 1 1 0 1 0" "perf-full-fixed 0 1 1 0 0 2" "validate-continuous-two 1 2 1 2 1 2" "validate-skipped 1 0 1 0 1 2" "validate-style 1 1 1 3 1 2";do set -- $spec; run A-alt78 "$1" A-main-r18 "$2" "$3" "$4" "$5" "$6" 0 "$7";done
for n in A-main A-incidental A-blocked-staging;do python verify_los_r18.py "evidence/$n";done
python verify_r18.py
