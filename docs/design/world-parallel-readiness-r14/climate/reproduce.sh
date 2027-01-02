#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json replay.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python pressure_check.py 4 R14S
python pressure_check.py 5 R14S
for l in 2 3 4;do python vector_check.py "$l";done
for name in wave_B wave_C;do
 python pv_reference_check.py "$name"
 for l in 2 3 4;do for c in R14D R14V R14F;do python assess_mean.py 1250000 "$name" "$l" 1 normal "$c";done;done
 python assess_mean.py 1250000 "$name" 4 1 normal R14S
 python assess_mean.py 6371220 "$name" 4 1 normal R14V
done
python assess_mean.py 1250000 wave_B 3 2 normal R14V
python assess_mean.py 1250000 wave_B 3 1 no_coriolis R14V
python assess_mean.py 1250000 wave_B 3 1 no_relative_vorticity R14V
if grep -q 'NUM-wave_B-5-1250000-R14V-1-normal.json' replay.sha256;then python assess_mean.py 1250000 wave_B 5 1 normal R14V;fi
python summarize.py
sha256sum -c replay.sha256
