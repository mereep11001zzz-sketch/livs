#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json replay.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for l in 2 3 4 5;do python pressure_check.py "$l" R11;python pressure_check.py "$l" R12;done
for l in 2 3 4;do python pressure_check.py "$l" R12Q;done
for name in wave_B wave_C;do
 for l in 2 3 4;do python assess.py 1250000 "$name" "$l" R12;python assess.py 1250000 "$name" "$l" R12Q;done
 python assess.py 6371220 "$name" 4 R12
done
python assess.py 1250000 wave_B 3 R12 2
python assess.py 1250000 wave_B 3 R12 1 no_coriolis
python assess.py 1250000 wave_B 3 R12 1 no_relative_vorticity
python assess.py 1250000 wave_B 5 R12
python summarize.py
sha256sum -c replay.sha256
