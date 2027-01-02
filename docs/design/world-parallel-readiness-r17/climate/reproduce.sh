#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")";tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json replay.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for n in wave_B wave_C;do for l in 2 3 4;do python assess_mean.py 1250000 "$n" "$l" 1 normal R17D;done;python assess_mean.py 1250000 "$n" 2 1 normal R17Q;done
for c in R17M R17C;do python assess_mean.py 1250000 wave_B 4 1 normal "$c";done
for c in normal no_coriolis no_relative_vorticity;do if [ "$c" = normal ];then n=2;else n=1;fi;python assess_mean.py 1250000 wave_B 3 "$n" "$c" R17D;done
if grep -q 'NUM-wave_B-5-1250000-R17D-1-normal.json' replay.sha256;then python assess_mean.py 1250000 wave_B 5 1 normal R17D;fi
for l in 2 3 4 5;do if grep -q "ORDER-$l.json" replay.sha256;then python bench_order.py "$l";fi;done
for l in 2 3 4;do python tendency_check.py "$l" R17D;done
python tendency_check.py 2 R17Q
python cache_check.py
python summarize_r17.py
sha256sum -c replay.sha256
