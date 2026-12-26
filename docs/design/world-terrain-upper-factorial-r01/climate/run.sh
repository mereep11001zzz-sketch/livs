#!/bin/bash
set -euo pipefail
s=/tmp/livs-w110-shared
p=/tmp/livs-w115-climate
case=$1
epatch=$2
module=$3
export W115_TREATMENT=$case
export W115_UPPER_MODULE=$module
export W112_D_CONTROL=/tmp/livs-w111-climate/D/climate-candidate.npz
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p "$p/$case"
python "$p/build-climate.py" W58 "$s" "$p/$case" /tmp/livs-w109-ocean-work/L-ocean-current-candidate.npz /tmp/livs-w110-oldW58/climate-candidate.npz "$s/L-from-C-height-patch.npz" /tmp/livs-w111-terrain/D-from-L-height-patch.npz "$epatch" | tee "$p/$case/run.log"
