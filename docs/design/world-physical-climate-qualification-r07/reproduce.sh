#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python fetch_reference.py
python dynamics.py > dynamics.log
OPENBLAS_NUM_THREADS=1 python sphere.py > sphere.log
python vertical.py > vertical.log
# Separate radiation Python dependencies for exact matching.
PYTHONPATH=deps python radiation.py > radiation.log
python audit.py > audit.log
MPLCONFIGDIR="$PWD/.mpl" python figures.py >figure.log 2>&1
