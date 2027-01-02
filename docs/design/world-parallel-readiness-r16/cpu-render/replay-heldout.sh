#!/usr/bin/env bash
set -euo pipefail
R="$(cd "$(dirname "$0")" && pwd)"; C="$(realpath "${1:?R15 contract directory}")"; OUT="${2:?output directory}"
E="$C/w142-r15"; M="$C/third-party/meshoptimizer"; P="$C/third-party/r13-jolt"; A15="$C/third-party/r15-route"; A14="$C/third-party/r14-route"; A13="$C/third-party/r13-route"; A="$C/third-party/r12-route"; A11="$C/third-party/r11-route"; OLD="$C/third-party/r10-ai"; J="$C/third-party/jolt"
mkdir -p "$OUT"
for n in dirty rank; do
 g++ -std=c++17 -O2 -I"$R/src" -I"$E/prior/engine/src" -I"$E/src" -I"$M" -I"$P" -I"$A15" -I"$A14" -I"$A13" -I"$A" -I"$A11" -I"$OLD" "$R/src/${n}_bench.cpp" "$E/prior/engine/src/asset.cpp" "$E/prior/engine/src/renderer.cpp" "$M"/{vcacheoptimizer,indexanalyzer,indexgenerator,allocator}.cpp "$A15/liblivs_route_r15.a" "$A14/liblivs_route_r14.a" "$A13/liblivs_route_r13.a" "$A/liblivs_route_r12.a" "$A11/liblivs_route.a" "$OLD/liblivs_ai.a" "$P/liblivs_physics_bridge.a" "$J/libJolt.a" -pthread -lcrypto -o "$OUT/$n"
done
for n in A-main A-static B-other; do
 l=A-alt78; [ "$n" = B-other ] && l=B-full-test-room
 "$OUT/dirty" "$E/FX01-original.glb" "$C/input/$l.glb" "$C/input/$l-fixture.tsv" "$C/evidence/$n/render-ledger.tsv" "$OUT/heldout-$n" 0
done
"$OUT/rank" "$E/FX01-original.glb" "$C/input/A-alt78.glb" "$C/input/A-alt78-fixture.tsv" "$C/evidence/A-main/render-ledger.tsv" "$OUT/rank-A-main" 0
