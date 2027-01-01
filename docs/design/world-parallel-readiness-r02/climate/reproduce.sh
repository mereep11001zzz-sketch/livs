#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=${TMPDIR:-/tmp}/livs-q01-mpl
python run.py >run.log
python run_refined.py >refined.log
python audit_geometry.py
python plot.py
