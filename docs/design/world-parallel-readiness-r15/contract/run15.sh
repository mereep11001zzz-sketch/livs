#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
run(){ local layout=$1 name=$2 input=$3;shift 3;build/livs_w142_r15 --r15 w142-r15/FX01-original.glb "input/$layout.glb" "input/$layout-fixture.tsv" "input/$input.txt" - "evidence/$name" "$@" >/dev/null;}
run A-alt78 A-main A-main-r15 1 1 1 0 1 0
run A-alt78 A-static A-static-r15 1 1 1 0 1 1
run A-alt78 A-stationary A-stationary-r15 1 1 1 0 1 0
run A-alt78 A-approve A-approve-r15 1 1 1 0 1 0
run A-alt78 A-ordinary-yield A-ordinary-yield-r15 1 1 1 0 1 0
run B-full-test-room B-other B-r15 1 1 1 0 1 0
for spec in "perf-auto-fixed 0 1 1 0 1" "perf-full-fixed 0 1 1 0 0" "perf-auto-switch 0 1 1 1 1" "perf-full-switch 0 1 1 1 0" "perf-auto-continuous 0 1 1 2 1" "perf-direct-continuous 0 1 1 2 2" "perf-full-continuous 0 1 1 2 0" "validate-continuous-two 1 2 1 2 1" "validate-style 1 1 1 3 1" "validate-low-switch 1 1 0 1 1" "perf-old-observation 0 1 1 0 1";do
 set -- $spec; obs=1; if [[ $1 == perf-old-observation ]];then obs=0;fi
 run A-alt78 "$1" A-main-r15 "$2" "$3" "$4" "$5" "$6" 0 "$obs"
done
for n in A-main A-static A-stationary A-approve A-ordinary-yield;do python verify_los_r15.py "evidence/$n";done
python verify_r15.py
