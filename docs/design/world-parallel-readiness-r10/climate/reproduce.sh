#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json replay.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for name in wave_A wave_B;do
 python spectral.py "$name"
 python ref_fine.py "$name"
 for l in 2 3 4;do python assess.py 1250000 "$name" "$l" R07;python assess.py 1250000 "$name" "$l" R09;done
 python assess.py 1250000 "$name" 4 R08
 python assess.py 6371220 "$name" 4 R07
 python assess.py 6371220 "$name" 4 R09
done
python assess.py 1250000 wave_A 3 R09 2
python assess.py 1250000 wave_A 3 R09 1 no_coriolis
python assess.py 1250000 wave_A 3 R09 1 no_relative_vorticity
python compare_reference.py
python summarize.py
sha256sum -c replay.sha256
