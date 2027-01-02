#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
run(){ local name=$1 input=$2;shift 2;build/livs_w142_r21 --r21 "input/$input-r21.txt" - "evidence/$name" "$@"; }
for n in normal swapped alt-fresh staggered no-consent withdraw-left withdraw-right early-reposition late-reposition late-recovery revoke wrong-authority;do run "support-${n}21" "support-$n" 1 0 1;done
run r21-geometry support-normal 1 0 0
run r21-instant support-normal 1 0 2
run r21-normal-live support-normal 0 1 1
run r21-normal-double support-normal 0 2 1
python verify_r21.py
