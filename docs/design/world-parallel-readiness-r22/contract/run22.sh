#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
run(){ local name=$1 fixture=$2 input=$3;shift 3;build/livs_w142_r22 --r22 "input/$fixture-r22-fixture.txt" "input/$input-r22.txt" - "evidence/$name" "$@"; }
for n in calibration heldout-open heldout-blocked heldout-hidden;do run "${n}22" "$n" main 1 0 1;done
for n in no-consent no-contact withdraw new-session wrong-authority;do run "${n}22" heldout-open "$n" 1 0 1;done
run r22-geometry heldout-open main 1 0 0
run r22-instant heldout-open main 1 0 2
run r22-live heldout-open main 0 1 1
run r22-double heldout-open main 0 2 1
python verify_r22.py
