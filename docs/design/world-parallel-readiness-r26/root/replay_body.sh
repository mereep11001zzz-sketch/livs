#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";B="$(realpath "$P/..")";R="${1:-$P/readback/restored}"
T="$(mktemp -d "$B/r26-body-replay.XXXXXX")";trap 'rm -rf "$T"' EXIT
for i in $(seq -w 4 25);do ln -s "$B/parallel-r$i" "$T/parallel-r$i";done
mkdir -p "$T/parallel-r26";cp -a "$R/body" "$T/parallel-r26/"
cd "$T/parallel-r26/body"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python replay.py
for f in R26-REPLAY.json;do cmp "$f" "$R/body/$f";echo "Recovered exact $f";done
