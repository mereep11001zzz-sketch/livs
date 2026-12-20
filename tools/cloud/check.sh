#!/usr/bin/env bash
# Mandatory baseline: Blender CPU -> editable original -> GLB -> Godot import.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
: "${LIVS_BLENDER:?source the env.sh emitted by bootstrap.sh}"
: "${LIVS_GODOT:?source the env.sh emitted by bootstrap.sh}"
[[ $# == 1 && $1 == /* ]] || { echo 'Use one fresh absolute output path' >&2; exit 2; }
out="$(realpath -m -- "$1")"
[[ "$out/" != "$root/"* ]] || { echo 'Outputs must be kept outside the public checkout' >&2; exit 2; }
export XDG_DATA_HOME="$out/user-data" XDG_CONFIG_HOME="$out/config" XDG_CACHE_HOME="$out/cache"
mkdir "$out"
mkdir "$out/import"
{
  "$LIVS_BLENDER" --version | sed -n '1p'
  "$LIVS_GODOT" --version
  if command -v nvidia-smi >/dev/null && nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv; then
    echo 'GPU enumerated; AI inference NOT_RUN'
  else
    echo 'NVIDIA GPU not verified; AI inference NOT_RUN'
  fi
} > "$out/capabilities.txt" 2>&1
"$LIVS_BLENDER" -b -t 2 --disable-autoexec --python-exit-code 1 --python "$root/tools/cloud/fixture.py" -- "$out" > "$out/blender.log" 2>&1
for f in sample.blend sample.png import/sample.glb; do test -s "$out/$f"; done
cp "$root/tools/cloud/verify_glb.gd" "$out/import/"
printf 'config_version=5\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n' > "$out/import/project.godot"
"$LIVS_GODOT" --headless --path "$out/import" --import > "$out/import.log" 2>&1
"$LIVS_GODOT" --headless --path "$out/import" --script res://verify_glb.gd > "$out/verify_glb.log" 2>&1
grep -q 'LIVS_FIXTURE_PASS' "$out/verify_glb.log"
python3 "$root/game/reunion/tests/world/verify.py" --godot "$LIVS_GODOT" --soak --out "$out/world.json"
printf 'PASS CPU fixture and Reunion world. AI inference, native Windows and art approval NOT_RUN.\n'
