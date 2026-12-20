#!/usr/bin/env bash
# Full Linux developer smoke. No network access or external game engine.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUT="${1:-$(mktemp -d)}"
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
BLENDER="${BLENDER:-blender}"
PYTHON="${PYTHON:-python3}"
command -v "$BLENDER" >/dev/null || { echo 'Missing Blender; install in the environment, not from this smoke.' >&2; exit 2; }
command -v "$PYTHON" >/dev/null || { echo 'Missing Python 3.' >&2; exit 2; }
for artifact in "$OUT/build" "$OUT/livs-unit-cube.glb" "$OUT/invalid-fixture.glb" "$OUT/invalid-fixture.log" "$OUT/mcp-rig.log" "$OUT/mcp-geometry-nodes.json"; do
  if [[ -e "$artifact" || -L "$artifact" ]]; then
    printf 'Choose a fresh output directory: %s already exists.\n' "$artifact" >&2
    exit 2
  fi
done
"$BLENDER" --version | sed -n '1p'
"$PYTHON" --version
command -v "${CXX:-g++}" >/dev/null && "${CXX:-g++}" --version | sed -n '1p'
PYTHON="$PYTHON" bash "$ROOT/tools/cloud/native-build.sh" "$OUT/build"
"$PYTHON" -B "$ROOT/tools/cloud/native-evidence.py" verify "$OUT/build"
"$BLENDER" --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python "$ROOT/tools/cloud/art_glb.py" -- export "$OUT/livs-unit-cube.glb"
"$PYTHON" -B "$ROOT/tools/cloud/art_glb.py" verify "$OUT/livs-unit-cube.glb"
printf 'bad' > "$OUT/invalid-fixture.glb"
if "$PYTHON" -B "$ROOT/tools/cloud/art_glb.py" verify "$OUT/invalid-fixture.glb" > "$OUT/invalid-fixture.log" 2>&1; then
  echo 'Invalid GLB unexpectedly passed.' >&2
  exit 1
fi
env -u LIVS_GODOT LIVS_BLENDER="$BLENDER" "$PYTHON" -B "$ROOT/tools/cloud/mcp/test_stdio.py" | tee "$OUT/mcp-rig.log"
LIVS_BLENDER="$BLENDER" "$PYTHON" -B "$ROOT/tools/cloud/mcp/test_geometry_nodes.py" > "$OUT/mcp-geometry-nodes.json"
"$PYTHON" -c 'import json,sys; result=json.load(open(sys.argv[1],encoding="utf-8")); assert result["status"] == "PASS"; print("PASS MCP Geometry Nodes: ", len(result["variants"]), " variants", sep="")' "$OUT/mcp-geometry-nodes.json"
printf 'PASS: Native Linux, static GLB, MCP rig/PBR and Geometry Nodes. Runtime GLB import, GPU and Windows excluded.\nArtifacts: %s\n' "$OUT"
