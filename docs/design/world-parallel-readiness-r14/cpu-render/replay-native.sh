#!/usr/bin/env bash
set -euo pipefail
R="$(cd "$(dirname "$0")" && pwd)"
C="$(realpath "${1:?R14 contract directory}")"
OUT="${2:?output directory}"
E="$C/w142-r14"; M="$C/third-party/meshoptimizer"; P="$C/third-party/r13-jolt"; A14="$C/../cpu-ai"; A13="$C/third-party/r13-route"; A="$C/third-party/r12-route"; A11="$C/third-party/r11-route"; OLD="$C/third-party/r10-ai"; J="$C/third-party/jolt"
mkdir -p "$OUT"
cmp "$R/src/r14_render.hpp" "$E/src/r14_render.hpp"
g++ -std=c++17 -O2 -I"$E/src" -I"$E/prior/engine/src" -I"$M" -I"$P" -I"$A14" -I"$A13" -I"$A" -I"$A11" -I"$OLD" "$E/src/main.cpp" "$E/prior/engine/src/asset.cpp" "$E/prior/engine/src/renderer.cpp" "$M"/{allocator,indexgenerator,indexanalyzer,vcacheoptimizer}.cpp "$P/liblivs_physics_bridge.a" "$A14/liblivs_route_r14.a" "$A13/liblivs_route_r13.a" "$A/liblivs_route_r12.a" "$A11/liblivs_route.a" "$OLD/liblivs_ai.a" "$J/libJolt.a" -lcrypto -pthread -o "$OUT/native"
python "$R/replay_native.py" "$C" "$OUT"
