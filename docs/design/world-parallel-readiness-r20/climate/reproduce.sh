#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")";tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json replay.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LIVS_GEOM_CACHE="$tmp/cache"
for n in wave_B wave_C;do for l in 2 3 4;do for c in R19Q R20Q R20B R20M R20T;do python assess_mean.py 1250000 "$n" "$l" 1 normal "$c";done;done;done
for c in normal no_coriolis no_relative_vorticity;do if [ "$c" = normal ];then n=2;else n=1;fi;python assess_mean.py 1250000 wave_B 3 "$n" "$c" R20Q;done
if grep -q 'NUM-wave_B-5-1250000-R20Q-1-normal.json' replay.sha256;then python assess_mean.py 1250000 wave_B 5 1 normal R20Q;fi
for l in 2 3 4;do for c in R20Q R20B R20M;do python tendency_check.py "$l" "$c";done;python estimator_check.py "$l";python toroidal_estimator_check.py "$l";python pressure_cache_check.py "$l";done
python tendency_check.py 4 R20T
python summarize_r20.py
sha256sum -c replay.sha256
