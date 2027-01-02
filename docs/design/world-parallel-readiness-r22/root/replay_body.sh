#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";B="$(realpath "$P/..")";R="${1:-$P/readback/restored}"
T="$(mktemp -d "$B/r22-body-replay.XXXXXX")";trap 'rm -rf "$T"' EXIT
for i in $(seq -w 4 21);do ln -s "$B/parallel-r$i" "$T/parallel-r$i";done
mkdir -p "$T/parallel-r22";cp -a "$R/body" "$T/parallel-r22/"
cd "$T/parallel-r22/body"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python replay.py;python controls.py
for f in R22-REPLAY.json R22-CONTROLS.json;do cmp "$f" "$R/body/$f";echo "Recovered exact $f";done
