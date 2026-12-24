#!/bin/bash
set -eu
export OPENBLAS_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
here="$(cd -- "$(dirname -- "$0")" && pwd)"
out="${1:?An unused output directory is required}"
python3 -B "$here/generate.py" "$out"
env -u PYTHONPATH blender -b --factory-startup --disable-autoexec -t 2 \
    --python-exit-code 1 --python "$here/assemble.py" -- \
    "$out/surface.npz" "$out/source.blend"
env -u PYTHONPATH blender -b --factory-startup --disable-autoexec -t 2 \
    "$out/source.blend" --python-exit-code 1 --python "$here/verify.py" -- \
    "$out/landmarks.json" "$out/controls.json"
env -u PYTHONPATH blender -b --factory-startup --disable-autoexec -t 2 \
    "$out/source.blend" --python-exit-code 1 --python "$here/contacts8.py" -- \
    "$out/connection-proximity.json"
