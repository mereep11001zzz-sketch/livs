#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")";tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json replay.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for name in wave_B wave_C;do for l in 2 3 4;do for c in R16N R16P R16A R16U R16G;do python assess_mean.py 1250000 "$name" "$l" 1 normal "$c";done;done;done
for c in normal no_coriolis no_relative_vorticity;do if [ "$c" = normal ];then n=2;else n=1;fi;python assess_mean.py 1250000 wave_B 3 "$n" "$c" R16G;done
for c in R16A R16G;do if grep -q "NUM-wave_B-5-1250000-$c-1-normal.json" replay.sha256;then python assess_mean.py 1250000 wave_B 5 1 normal "$c";fi;done
for l in 2 3 4;do for c in R16A R16U R16N R16P R16G;do python tendency_check.py "$l" "$c";done;done
python summarize_r16.py
sha256sum -c replay.sha256
