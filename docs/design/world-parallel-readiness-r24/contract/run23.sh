#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
run(){ local name=$1 fixture=$2 input=$3;shift 3;build/livs_w142_r23 --r23 "input/$fixture-r23-fixture.txt" "input/$input-r23.txt" - "evidence/$name" "$@"; }
build/livs_w142_r23 --r23-los input/closed-los-r23.txt evidence/closed-los.jsonl
run calibration23 calibration calibration 1 0 1
for n in general-open general-blocked grazing-hidden weak-body wide-reach;do run "${n}23" "$n" main 1 0 1;done
for n in insufficient-cap no-consent withdraw new-session wrong-authority;do run "${n}23" general-open "$n" 1 0 1;done
run r23-geometry general-open main 1 0 0
run r23-instant general-open main 1 0 2
run r23-live general-open main 0 1 1
run r23-double general-open main 0 2 1
python verify_r23.py
