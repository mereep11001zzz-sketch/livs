#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python source_lock.py
python dynamics_energy.py > energy-adjoint.log
python dynamics_pv.py > pv-constrained.log
python tendency.py > tendency.log
python long_time.py > long-time.log
python implementation_input.py
python summarize.py
