#!/usr/bin/env bash
set -euo pipefail
R="$(cd "$(dirname "$0")" && pwd)"; C="$(realpath "${1:?R18 contract directory}")"; OUT="${2:?output directory}"; NAME="${3:?native evidence profile}"
E="$C/w142-r18"; M="$C/third-party/meshoptimizer"; J="$C/third-party/jolt"
python - "$R/HELDOUT-INPUT-LOCK.json" "$C" <<'PY_LOCK'
import hashlib,json,sys
from pathlib import Path
for x in json.load(open(sys.argv[1]))['files']:
 p=Path(sys.argv[2])/x['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256'],p
PY_LOCK
mkdir -p "$OUT"
I=(); L=()
for n in 18 17 16 15 14 13 12 11; do
 d="$C/third-party/r$n-route"; I+=(-I"$d")
 if [ "$n" = 11 ]; then L+=("$d/liblivs_route.a");else L+=("$d/liblivs_route_r$n.a");fi
done
I+=(-I"$C/third-party/r10-ai"); L+=("$C/third-party/r10-ai/liblivs_ai.a")
P="$C/third-party/r18-jolt"
if [ ! -f "$P/liblivs_physics_bridge.a" ];then P="$C/../cpu-physics/build"; I+=(-I"$C/../cpu-physics");fi
I+=(-I"$P"); L+=("$P/liblivs_physics_bridge.a" "$J/libJolt.a")
g++ -std=c++17 -O2 -I"$R/src" -I"$E/prior/engine/src" -I"$E/src" -I"$M" "${I[@]}" "$R/src/heldout_bench.cpp" "$E/prior/engine/src/asset.cpp" "$E/prior/engine/src/renderer.cpp" "$M"/{vcacheoptimizer,indexanalyzer,indexgenerator,allocator}.cpp "${L[@]}" -pthread -lcrypto -o "$OUT/bench"
if [ "${BUILD_ONLY:-0}" = 1 ];then exit 0;fi
LAYOUT="$(awk 'NR==2{print $2}' "$C/evidence/$NAME/render-ledger.tsv")"
"$OUT/bench" "$E/FX01-original.glb" "$C/input/$LAYOUT.glb" "$C/input/$LAYOUT-fixture.tsv" "$C/evidence/$NAME/render-ledger.tsv" "$OUT/result" 1
