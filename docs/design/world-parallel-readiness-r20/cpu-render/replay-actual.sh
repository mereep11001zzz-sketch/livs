#!/usr/bin/env bash
set -euo pipefail
R="$(cd "$(dirname "$0")" && pwd)"; C="$(realpath "${1:?R19 contract directory}")"; OUT="${2:?output directory}"; NAME="${3:?native evidence profile}"
E="$C/w142-r20"; M="$C/third-party/meshoptimizer"; J="$C/third-party/jolt"
mkdir -p "$OUT"
cmp "$R/src/r19_render.hpp" "$E/src/r19_render.hpp"
I=(); L=()
for n in 20 19 18 17 16 15 14 13 12 11; do
 d="$C/third-party/r$n-route"; I+=(-I"$d")
 if [ "$n" = 11 ]; then L+=("$d/liblivs_route.a");else L+=("$d/liblivs_route_r$n.a");fi
done
I+=(-I"$C/third-party/r10-ai"); L+=("$C/third-party/r10-ai/liblivs_ai.a")
P="$C/third-party/r19-jolt"
if [ ! -f "$P/liblivs_physics_bridge.a" ];then P="$C/../cpu-physics/build"; I+=(-I"$C/../cpu-physics");fi
I+=(-I"$P"); L+=("$P/liblivs_physics_bridge.a" "$J/libJolt.a")
g++ -std=c++17 -O2 -I"$R/src" -I"$E/prior/engine/src" -I"$E/src" -I"$M" "${I[@]}" "$R/src/actual_bench.cpp" "$E/prior/engine/src/asset.cpp" "$E/prior/engine/src/renderer.cpp" "$M"/{vcacheoptimizer,indexanalyzer,indexgenerator,allocator}.cpp "${L[@]}" -pthread -lcrypto -o "$OUT/bench"
if [ "${BUILD_ONLY:-0}" = 1 ];then exit 0;fi
LAYOUT="$(awk 'NR==2{print $2}' "$C/evidence/$NAME/render-ledger.tsv")"
"$OUT/bench" "$E/FX01-original.glb" "$C/input/$LAYOUT.glb" "$C/input/$LAYOUT-fixture.tsv" "$C/evidence/$NAME/render-ledger.tsv" "$OUT/result" 1
