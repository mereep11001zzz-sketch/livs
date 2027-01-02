#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";B="$(realpath "$P/..")";R="${1:-$P/readback/restored}"
T="$(mktemp -d "$B/r21-supply-replay.XXXXXX")";trap 'rm -rf "$T"' EXIT
for i in $(seq -w 4 20);do ln -s "$B/parallel-r$i" "$T/parallel-r$i";done
mkdir -p "$T/parallel-r21"
cp -a "$R/supply" "$T/parallel-r21/"
cd "$T/parallel-r21/supply"
R21_OUTPUT="$T/output" sh replay.sh
