#!/bin/bash
set -euo pipefail
p=/tmp/livs-w116-climate
case=$1
forcing=$2
patch=$3
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p "$p/$case"
python "$p/build-physical.py" "$case" "$forcing" /tmp/livs-w110-shared "$patch" "$p/$case" /tmp/livs-w116-atmos/physical_column.py | tee "$p/$case/run.log"
