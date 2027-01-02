#!/usr/bin/env bash
set -euo pipefail
R="$(cd "$(dirname "$0")" && pwd)"; C="$(realpath "${1:?R19 contract directory}")"; OUT="${2:?output directory}"; NAME="${3:?native evidence profile}"
E="$C/w142-r19"; M="$C/third-party/meshoptimizer"
python - "$R/HELDOUT-INPUT-LOCK.json" "$C" <<'PY_LOCK'
import hashlib,json,sys
from pathlib import Path
for x in json.load(open(sys.argv[1]))['files']:
 p=Path(sys.argv[2])/x['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256'],p
PY_LOCK
mkdir -p "$OUT"
# Exact existing native geometry/Scene prefix and combined renderer, excluding unrelated route/physics runtime translation unit.
python - "$E/src/main.cpp" "$R/src/actual_bench.cpp" "$OUT" <<'PY'
import sys,hashlib
from pathlib import Path
native=Path(sys.argv[1]).read_text();bench=Path(sys.argv[2]).read_text();O=Path(sys.argv[3])
prefix=native.split('#include "r09.hpp"',1)[0]
assert prefix.endswith('#include "combined.hpp"\n')
prefix+='\n#define LIVS_R11_CONTACT\n#define LIVS_R16_SAME_ENTITY\n#define LIVS_R18_TWO_OBJECTS\n#define LIVS_R19_TWO_LIVS\n#include "r19_render.hpp"\n'
bench=bench.split('#undef main\n',1)[1]
(O/'projection.cpp').write_text(prefix+bench)
PY
g++ -std=c++17 -O2 -I"$R/src" -I"$E/src" -I"$E/prior/engine/src" -I"$M" "$OUT/projection.cpp" "$E/prior/engine/src/asset.cpp" "$E/prior/engine/src/renderer.cpp" "$M"/{vcacheoptimizer,indexanalyzer,indexgenerator,allocator}.cpp -lcrypto -o "$OUT/bench"
if [ "${BUILD_ONLY:-0}" = 1 ];then exit 0;fi
LAYOUT="$(awk 'NR==2{print $2}' "$C/evidence/$NAME/render-ledger.tsv")"
"$OUT/bench" "$E/FX01-original.glb" "$C/input/$LAYOUT.glb" "$C/input/$LAYOUT-fixture.tsv" "$C/evidence/$NAME/render-ledger.tsv" "$OUT/result" 1
