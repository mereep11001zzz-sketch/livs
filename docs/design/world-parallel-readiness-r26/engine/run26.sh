#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
run(){ local name=$1 fixture=$2 input=$3;shift 3;build/livs_w142_r26 --r26 "input/$fixture-r26-fixture.txt" "input/$input-r26.txt" - "evidence/$name" "$@"; }
for n in main diagonal protect withdraw no-consent hold-only protect-no-command early-recontact;do run "${n}26" general-open "$n" 1 0 1;done
run blocked26 blocked blocked 1 0 1
run weak26 weak weak 1 0 1
run strict-onset26 strict-onset main 1 0 1
run r26-live general-open protect 0 1 1
run r26-geometry general-open protect 1 0 0
run r26-instant general-open protect 1 0 2
python verify_r26.py
