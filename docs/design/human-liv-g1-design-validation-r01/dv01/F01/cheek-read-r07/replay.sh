#!/usr/bin/env bash
# F06 and F07 are the fixed F01 directories. OUT must not exist.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
root="$(cd "$(dirname "$0")" && pwd)"
a="$(cd "$1" && pwd)"
b="$(cd "$2" && pwd)"
camera="$(realpath "$3")"
out="$4"
mkdir "$out"
cd "$out"
export TMPDIR="$PWD" MPLCONFIGDIR="$PWD/mpl"
for rev in 06 07; do
    if [[ "$rev" == 06 ]]; then mesh="$a/source.blend"; else mesh="$b/source.blend"; fi
    env -u PYTHONPATH blender -b --factory-startup --disable-autoexec -t 2 "$mesh" --python-exit-code 1 -P "$root/from_scene.py" -- "$camera" "$PWD"
    env -u PYTHONPATH blender -b --factory-startup --disable-autoexec -t 2 "$mesh" --python-exit-code 1 -P "$root/check_source.py" -- "$camera" "r$rev.npz" "edges-$rev.csv" "check-$rev.json"
done
cmp edges-06.csv edges-07.csv
python3 "$root/plot_rows.py"
python3 "$root/trace.py"
