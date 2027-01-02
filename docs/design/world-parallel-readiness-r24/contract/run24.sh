#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
run(){ local name=$1 fixture=$2 input=$3;shift 3;build/livs_w142_r24 --r24 "input/$fixture-r24-fixture.txt" "input/$input-r24.txt" - "evidence/$name" "$@"; }
for n in main hold-only interrupt withdraw no-consent wrong-authority new-session diagonal;do run "${n}24" general-open "$n" 1 0 1;done
run blocked24 blocked blocked 1 0 1
run weak24 weak main 1 0 1
run r24-live general-open main 0 1 1
run r24-geometry general-open main 1 0 0
run r24-instant general-open main 1 0 2
python verify_r24.py
