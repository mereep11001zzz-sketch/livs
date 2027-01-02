#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
run(){ local name=$1 fixture=$2 input=$3;shift 3;build/livs_w142_r25 --r25 "input/$fixture-r25-fixture.txt" "input/$input-r25.txt" - "evidence/$name" "$@"; }
for n in main diagonal protect withdraw no-consent hold-only protect-no-command;do run "${n}25" general-open "$n" 1 0 1;done
run blocked25 blocked blocked 1 0 1
run weak25 weak weak 1 0 1
run r25-live general-open protect 0 1 1
run r25-geometry general-open protect 1 0 0
run r25-instant general-open protect 1 0 2
python verify_r25.py
