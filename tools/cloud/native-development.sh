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
for artifact in "$OUT/build" "$OUT/livs-unit-cube.glb" "$OUT/invalid-fixture.glb"; do
  if [[ -e "$artifact" || -L "$artifact" ]]; then
    printf 'Choose a fresh output directory: %s already exists.\n' "$artifact" >&2
    exit 2
  fi
done
"$BLENDER" --version | sed -n '1p'
"$PYTHON" --version
command -v "${CXX:-g++}" >/dev/null && "${CXX:-g++}" --version | sed -n '1p'
bash "$ROOT/tools/cloud/native-build.sh" "$OUT/build"
"$BLENDER" --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python "$ROOT/tools/cloud/art_glb.py" -- export "$OUT/livs-unit-cube.glb"
"$PYTHON" -B "$ROOT/tools/cloud/art_glb.py" verify "$OUT/livs-unit-cube.glb"
printf 'bad' > "$OUT/invalid-fixture.glb"
if "$PYTHON" -B "$ROOT/tools/cloud/art_glb.py" verify "$OUT/invalid-fixture.glb" > "$OUT/invalid-fixture.log" 2>&1; then
  echo 'Invalid GLB unexpectedly passed.' >&2
  exit 1
fi
printf 'PASS: Native Linux and standalone static GLB handoff. Runtime GLB import, GPU and Windows excluded.\nArtifacts: %s\n' "$OUT"
