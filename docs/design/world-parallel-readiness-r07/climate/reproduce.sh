#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
origin="$PWD"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cp *.py DYNAMIC-GATES.json GATES-FROZEN.json replay.sha256 "$tmp/"
cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python higher.py
python local_improve.py
python independent.py
python summarize.py
sha256sum -c replay.sha256
