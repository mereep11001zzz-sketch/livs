#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json replay.sha256 "$tmp/"
cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for name in wave_B wave_C;do for l in 2 3 4;do for c in R15Q R15C;do python assess_mean.py 1250000 "$name" "$l" 1 normal "$c";done;done;done
for c in normal no_coriolis no_relative_vorticity;do if [ "$c" = normal ];then n=2;else n=1;fi;python assess_mean.py 1250000 wave_B 3 "$n" "$c" R15Q;done
for l in 2 3 4 5;do if grep -q "OFFGRID-$l.json" replay.sha256;then python geometry_only.py "$l";fi;done
if grep -q 'NUM-wave_B-5-1250000-R15Q-1-normal.json' replay.sha256;then python assess_mean.py 1250000 wave_B 5 1 normal R15Q;fi
for l in 2 3 4;do python tendency_check.py "$l";done
python summarize_r15.py
sha256sum -c replay.sha256
