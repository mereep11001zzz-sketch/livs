#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
run(){ local layout=$1 name=$2 input=$3;shift 3;build/livs_w142_r20 --r20 w142-r20/FX01-original.glb "input/$layout.glb" "input/$layout-fixture.tsv" "input/$input-r20.txt" - "evidence/$name" "$@"; }
run A-alt78 A-handoff20 A-handoff 1 1 1 0 1 0 2
run A-alt78 A-handoff-nodrive20 A-handoff-nodrive 1 1 1 0 1 0 2
run A-alt78 A-coop20 A-coop 1 1 1 0 1 2 2
run A-alt78 A-coop-one20 A-coop-one 1 1 1 0 1 2 2
run A-alt78 A-coop-no-consent20 A-coop-no-consent 1 1 1 0 1 2 2
run A-alt78 A-auto-cross20 A-auto-cross 1 1 1 0 1 1 2
run A-alt78 A-cross-control20 A-cross-control 1 1 1 0 1 1 2
run B-full-test-room B-other20 B-other 1 1 1 0 1 0 2
for spec in "r20-fixed-duplicate 0 1 1 0 1 0" "r20-fixed-rank 0 1 1 0 1 1" "r20-fixed-full 0 1 1 0 0 2" "r20-continuous-two 1 2 1 2 1 2" "r20-skipped 1 0 1 0 1 2" "r20-style 1 1 1 3 1 2";do set -- $spec;run A-alt78 "$1" A-coop "$2" "$3" "$4" "$5" "$6" 2 "$7";done
python verify_r20.py
