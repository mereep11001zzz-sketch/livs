#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
python source_lock.py
python refine.py > refine.log 2>&1 & a=$!
python local.py > local.log 2>&1 & b=$!
python local_ablation.py > ablation.log 2>&1 & c=$!
python local_adjoint.py > local-adjoint.log 2>&1 & d=$!
python local_split.py > local-split.log 2>&1 & e=$!
wait "$a"; wait "$b"; wait "$c"; wait "$d"; wait "$e"
python summarize.py
python plot.py
