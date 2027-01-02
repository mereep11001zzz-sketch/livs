#!/bin/sh
set -eu
cd "$(dirname "$0")"
export R20_OUTPUT="$PWD/replay"
export PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1
mkdir -p "$R20_OUTPUT"
python r20_model.py
python observations.py
python replay_selected.py
