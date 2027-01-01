#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=${TMPDIR:-/tmp}/livs-r03-plot
python lock.py
python precise_area.py > area.log
python nonlinear.py > nonlinear.log
python summarize.py
python plot.py
