#!/usr/bin/env bash
set -euo pipefail
R="$(cd "$(dirname "$0")" && pwd)"; C="$(realpath "${1:?R17 contract directory}")"; OUT="${2:?output directory}"
E="$C/w142-r17"; M="$C/third-party/meshoptimizer"; P="$C/third-party/r13-jolt"; A17="$C/third-party/r17-route"; A16="$C/third-party/r16-route"; A15="$C/third-party/r15-route"; A14="$C/third-party/r14-route"; A13="$C/third-party/r13-route"; A="$C/third-party/r12-route"; A11="$C/third-party/r11-route"; OLD="$C/third-party/r10-ai"; J="$C/third-party/jolt"
mkdir -p "$OUT"
cmp "$R/src/r17_render.hpp" "$E/src/r17_render.hpp"
cmp "$R/src/r17_observe.hpp" "$E/src/r17_observe.hpp"
g++ -std=c++17 -O2 -I"$E/prior/engine/src" -I"$M" -I"$P" -I"$A17" -I"$A16" -I"$A15" -I"$A14" -I"$A13" -I"$A" -I"$A11" -I"$OLD" "$E/src/main.cpp" "$E/prior/engine/src/asset.cpp" "$E/prior/engine/src/renderer.cpp" "$M"/{vcacheoptimizer,indexanalyzer,indexgenerator,allocator}.cpp "$A17/liblivs_route_r17.a" "$A16/liblivs_route_r16.a" "$A15/liblivs_route_r15.a" "$A14/liblivs_route_r14.a" "$A13/liblivs_route_r13.a" "$A/liblivs_route_r12.a" "$A11/liblivs_route.a" "$OLD/liblivs_ai.a" "$P/liblivs_physics_bridge.a" "$J/libJolt.a" -pthread -lcrypto -o "$OUT/native"
python "$R/replay_native.py" "$C" "$OUT"
