#!/bin/bash
set -euo pipefail
s=/tmp/livs-w110-shared
p=/tmp/livs-w116-climate
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export W112_D_CONTROL=/tmp/livs-w111-climate/D/climate-candidate.npz
mkdir -p "$p/F"
python "$p/build-F-legacy.py" W58 "$s" "$p/F" /tmp/livs-w109-ocean-work/L-ocean-current-candidate.npz /tmp/livs-w110-oldW58/climate-candidate.npz "$s/L-from-C-height-patch.npz" /tmp/livs-w111-terrain/D-from-L-height-patch.npz "$1" | tee "$p/F/run.log"
