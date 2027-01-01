#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B}.json FINE-wave_{A,B}.json replay.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python spectral.py wave_C
python ref_fine.py wave_C
python compare_reference.py
for name in wave_A wave_B wave_C;do
 for l in 2 3 4;do python assess.py 1250000 "$name" "$l" R09;python assess.py 1250000 "$name" "$l" R11;done
done
python assess.py 6371220 wave_B 4 R09
python assess.py 6371220 wave_B 4 R11
python assess.py 1250000 wave_B 3 R11 2
python assess.py 1250000 wave_B 3 R11 1 no_coriolis
python assess.py 1250000 wave_B 3 R11 1 no_relative_vorticity
python edgecheck.py
# Level-5 diagnostic only if its final numerical replay is in the manifest.
if grep -q 'NUM-wave_B-5-1250000-R11-1-normal.json' replay.sha256;then python assess.py 1250000 wave_B 5 R11;fi
python summarize.py
sha256sum -c replay.sha256
