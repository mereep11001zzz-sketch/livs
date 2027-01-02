#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";ROOT="$(realpath "$P/..")";R="${1:-$P/readback/restored}";T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
mkdir -p "$T/cpu-physics/results"
cp "$R/cpu-physics"/{physics_bridge.cpp,physics_bridge.h,build.sh,schedule_probe.cpp,geometry_probe.cpp,profiles.tsv,verify_control.py,prior_schedule_probe.cpp} "$T/cpu-physics/"
OSS_ROOT="$ROOT/oss-acquisition-r01" bash "$T/cpu-physics/build.sh"
"$T/cpu-physics/build/schedule_probe" "$T/cpu-physics/profiles.tsv" "$T/cpu-physics/results/controls.csv" >"$T/cpu-physics/results/control.log"
"$T/cpu-physics/build/geometry_probe" >"$T/cpu-physics/results/geometry.log"
python "$T/cpu-physics/verify_control.py"
g++ -O2 -std=c++17 -pthread "$T/cpu-physics/prior_schedule_probe.cpp" "$T/cpu-physics/build/liblivs_physics_bridge.a" "$ROOT/oss-acquisition-r01/build/jolt-cpu/libJolt.a" -o "$T/cpu-physics/build/prior_schedule_probe"
"$T/cpu-physics/build/prior_schedule_probe" "$ROOT/parallel-r17/readback/restored/cpu-physics/profiles.tsv" "$T/cpu-physics/results/prior-r17-pose.csv" >"$T/cpu-physics/results/prior-r17.log"
for n in build/liblivs_physics_bridge.a results/controls.csv results/control.log results/CONTROL-RESULT.json results/geometry.log results/prior-r17-pose.csv results/prior-r17.log; do cmp "$T/cpu-physics/$n" "$R/cpu-physics/$n"; echo "Recovered exact cpu-physics/$n"; done
