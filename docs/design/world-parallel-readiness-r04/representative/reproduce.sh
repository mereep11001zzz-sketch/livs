#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python source_lock.py
python acquire.py
python strict_search.py
python strict_refined.py
python continuous.py
python child_step.py
python manipulation.py
python anthropometry.py
python verify.py
sha256sum -c replay-before.sha256
