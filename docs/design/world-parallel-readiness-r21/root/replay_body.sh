#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";B="$(realpath "$P/..")";R="${1:-$P/readback/restored}"
T="$(mktemp -d "$B/r21-body-replay.XXXXXX")";trap 'rm -rf "$T"' EXIT
for i in $(seq -w 4 20);do ln -s "$B/parallel-r$i" "$T/parallel-r$i";done
mkdir -p "$T/parallel-r21";cp -a "$R/body" "$T/parallel-r21/"
cd "$T/parallel-r21/body"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python replay.py;python controls.py
for f in R21-REPLAY.json R21-CONTROLS.json;do cmp "$f" "$R/body/$f";echo "Recovered exact $f";done
