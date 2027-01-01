#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python local_timecheck.py > local-time.log 2>&1
python plot_time.py > plot-time.log 2>&1
sha256sum -c replay-time.sha256
