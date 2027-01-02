#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)"; R="${1:-$P/readback/restored}"
T="$(mktemp -d)";trap 'rm -rf "$T"' EXIT
bash "$R/cpu-render/replay-support.sh" "$R/contract" "$T" support-late-recovery21
for f in checks.json frames.csv endpoint-verification.json;do
 ref="$R/cpu-render/results/recovered/$f"
 if test ! -f "$ref";then
  ref=$(find "$R/cpu-render/results" -path "*late-recovery*/$f" -print -quit)
 fi
 test -f "$ref";cmp "$T/result/$f" "$ref";echo "Recovered exact $f"
done
