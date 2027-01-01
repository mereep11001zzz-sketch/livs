#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=${TMPDIR:-/tmp}/livs-r04-air-mpl
python source_lock.py
python dynamics.py > dynamic.log
python dynamics_affine.py > affine.log
python dynamics_fv.py > fv.log
python time_order.py > time.log
python pv_diagnostic.py > pv.log
python summarize.py
python rest_normalization.py
python plot.py
