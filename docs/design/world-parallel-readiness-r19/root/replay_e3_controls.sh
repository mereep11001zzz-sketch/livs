#!/bin/bash
set -euo pipefail
base=$(cd "$(dirname "$0")/.." && pwd); src="${1:-$base/cpu-physics}"; work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp "$src"/{physics_bridge.cpp,physics_bridge.h,build.sh,schedule_probe.cpp,profiles.tsv,verify_control.py} "$work"
export OSS_ROOT="${OSS_ROOT:-$(realpath "$base/../oss-acquisition-r01")}"
cd "$work"; mkdir results; bash build.sh; build/schedule_probe profiles.tsv results/controls.csv >results/run.log
python verify_control.py
for f in controls.csv run.log CONTROL-RESULT.json; do cmp "results/$f" "$src/results/$f"; sha256sum "results/$f"; done
