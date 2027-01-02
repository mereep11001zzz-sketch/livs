#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)"; R="${1:-$P/readback/restored}"
T="$(mktemp -d)";trap 'rm -rf "$T"' EXIT
bash "$R/cpu-render/replay-approach.sh" "$R/contract" "$T" heldout-blocked22
for f in checks.json frames.csv;do cmp "$T/result/$f" "$R/cpu-render/results/native-heldout-blocked/$f";echo "Recovered exact $f";done
cmp "$T/result/endpoint-verification.json" "$R/cpu-render/results/recovered-verification.json";echo "Recovered exact endpoint-verification.json"
