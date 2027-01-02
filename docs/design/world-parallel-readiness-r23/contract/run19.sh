#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
run(){ local layout=$1 name=$2 input=$3;shift 3;build/livs_w142_r19 --r19 w142-r19/FX01-original.glb "input/$layout.glb" "input/$layout-fixture.tsv" "input/$input-r19.txt" - "evidence/$name" "$@"; }
run A-alt78 A-main19 A-main 1 1 1 0 1 0 2
run A-alt78 A-contention19 A-contention 1 1 1 0 1 0 2
run A-alt78 A-important19 A-important 1 1 1 0 1 0 2
run A-alt78 A-cross19 A-cross 1 1 1 0 1 1 2
run A-alt78 A-cross-uncontrolled19 A-cross-uncontrolled 1 1 1 0 1 1 2
run B-full-test-room B-other19 B-other 1 1 1 0 1 0 2
for spec in "r19-fixed-duplicate 0 1 1 0 1 0" "r19-fixed-rank 0 1 1 0 1 1" "r19-fixed-full 0 1 1 0 0 2" "r19-continuous-two 1 2 1 2 1 2" "r19-skipped 1 0 1 0 1 2" "r19-style 1 1 1 3 1 2";do set -- $spec;run A-alt78 "$1" A-main "$2" "$3" "$4" "$5" "$6" 0 "$7";done
python verify_r19.py
