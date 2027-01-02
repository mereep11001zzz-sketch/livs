#!/usr/bin/env bash
set -euo pipefail
R="$(cd "$(dirname "$0")" && pwd)"; C="$(realpath "${1:?R16 or R17 contract directory}")"; OUT="${2:?output directory}"; ROUND="${3:?r16 or r17}"
E="$C/w142-$ROUND"; M="$C/third-party/meshoptimizer"; P="$C/third-party/r13-jolt"; A16="$C/third-party/r16-route"; A15="$C/third-party/r15-route"; A14="$C/third-party/r14-route"; A13="$C/third-party/r13-route"; A="$C/third-party/r12-route"; A11="$C/third-party/r11-route"; OLD="$C/third-party/r10-ai"; J="$C/third-party/jolt"
python - "$R/HELDOUT-INPUT-LOCK.json" "$C" <<'PY_LOCK'
import json,hashlib,sys
from pathlib import Path
for x in json.load(open(sys.argv[1]))['files']:
 p=Path(sys.argv[2])/x['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256'],p
PY_LOCK
mkdir -p "$OUT"; extraI=();extraLib=()
if [ "$ROUND" = r17 ];then
 n=A-finish;src=heldout_bench.cpp;A17="$C/third-party/r17-route";extraI=(-I"$A17");extraLib=("$A17/liblivs_route_r17.a")
else
 n=A-main;src=heldout_bench.cpp
fi
g++ -std=c++17 -O2 -I"$R/src" -I"$E/prior/engine/src" -I"$E/src" -I"$M" -I"$P" "${extraI[@]}" -I"$A16" -I"$A15" -I"$A14" -I"$A13" -I"$A" -I"$A11" -I"$OLD" "$R/src/$src" "$E/prior/engine/src/asset.cpp" "$E/prior/engine/src/renderer.cpp" "$M"/{vcacheoptimizer,indexanalyzer,indexgenerator,allocator}.cpp "${extraLib[@]}" "$A16/liblivs_route_r16.a" "$A15/liblivs_route_r15.a" "$A14/liblivs_route_r14.a" "$A13/liblivs_route_r13.a" "$A/liblivs_route_r12.a" "$A11/liblivs_route.a" "$OLD/liblivs_ai.a" "$P/liblivs_physics_bridge.a" "$J/libJolt.a" -pthread -lcrypto -o "$OUT/bench"
python "$R/extract_queries.py" "$C/evidence/$n/trace.jsonl" "$OUT/queries.tsv"
"$OUT/bench" "$E/FX01-original.glb" "$C/input/A-alt78.glb" "$C/input/A-alt78-fixture.tsv" "$C/evidence/$n/render-ledger.tsv" "$OUT/result" 1 "$OUT/queries.tsv"
