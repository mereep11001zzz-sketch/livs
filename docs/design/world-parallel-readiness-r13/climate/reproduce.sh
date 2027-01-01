#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json replay.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python quadrature_check.py
python fastcheck.py
for l in 2 3 4;do python pressure_check.py "$l" R13P;python pressure_check.py "$l" R13A;done
python pressure_check.py 4 R13S
for l in 3 4;do python pressure_check.py "$l" R13L;done
for name in wave_B wave_C;do
 for l in 2 3 4;do python assess.py 1250000 "$name" "$l" R13P;python assess_mean.py 1250000 "$name" "$l";done
 for l in 3 4;do python assess_reduced.py 1250000 "$name" "$l";done
 python assess_mean.py 6371220 "$name" 4
done
python assess_mean.py 1250000 wave_B 3 2
python assess_mean.py 1250000 wave_B 3 1 no_coriolis
python assess_mean.py 1250000 wave_B 3 1 no_relative_vorticity
# additional high resolution is included only if the result was frozen
if grep -q 'PRESSURE-5-R13A.json' replay.sha256;then python pressure_check.py 5 R13A;fi
if grep -q 'NUM-wave_B-5-1250000-R13A-1-normal.json' replay.sha256;then python assess_mean.py 1250000 wave_B 5;fi
python summarize.py
sha256sum -c replay.sha256
