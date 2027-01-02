#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")";tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json replay.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for n in wave_B wave_C;do for l in 2 3 4;do for c in R19H R19A R19B R19Q;do python assess_mean.py 1250000 "$n" "$l" 1 normal "$c";done;done;done
for c in normal no_coriolis no_relative_vorticity;do if [ "$c" = normal ];then n=2;else n=1;fi;python assess_mean.py 1250000 wave_B 3 "$n" "$c" R19B;done
if grep -q 'NUM-wave_B-5-1250000-R19B-1-normal.json' replay.sha256;then python assess_mean.py 1250000 wave_B 5 1 normal R19B;fi
for l in 2 3 4;do for c in R19H R19A R19B;do python tendency_check.py "$l" "$c";done;python product_operator_check.py "$l" R19B;python reference_flux_check.py "$l";python reference_flux_exact_check.py "$l";python quadrature_reference_check.py "$l";python matched_rhs_cost.py "$l";done
python tendency_check.py 4 R19Q
python summarize_r19.py
sha256sum -c replay.sha256
