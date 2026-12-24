#!/usr/bin/env bash
# Usage from any directory: bash /path/to/run.sh check /absolute/path/to/new-folder
set -euo pipefail
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
unset PYTHONOPTIMIZE
root=$(cd -- "$(dirname -- "$0")" && pwd -P)
cd "$root"
mode="${1:-}"
case "$mode" in
  inspect) python3 -B src/readback.py inspect; exit 0 ;;
  check|rebuild|film|native|pulse) ;;
  *) echo 'usage: bash run.sh inspect | {check|native|rebuild|film|pulse} /absolute/new/folder' >&2; exit 2 ;;
esac
test "$#" -eq 2 && [[ "$2" == /* ]] || { echo 'an absolute output path is required' >&2; exit 2; }
out=$(realpath -m -- "$2")
[[ "$out" != "$root" && "$out" != "$root/"* && ! -e "$out" ]] ||
  { echo 'use a new directory outside the published package' >&2; exit 2; }
mkdir -p -- "$(dirname "$out")"
mkdir -- "$out"
mkdir -- "$out"/{tmp,config,extensions,cache}
export TMPDIR="$out/tmp" BLENDER_USER_CONFIG="$out/config" BLENDER_USER_EXTENSIONS="$out/extensions" XDG_CACHE_HOME="$out/cache"
exec > >(tee "$out/run.log") 2>&1
echo "LIVS deformable R01 | mode $mode"
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then git rev-parse HEAD; fi
if [[ "$mode" == pulse ]]; then
    python3 -B src/pulse.py "$out/pulse"
    echo 'COMPLETE pulse'
    exit 0
fi
if [[ "$mode" == native ]]; then
    python3 -B src/readback.py native "$out/cpu"
    exit 0
fi
python3 -B src/readback.py inspect
python3 -B src/probe.py > "$out/environment.json"
cat "$out/environment.json"
if [[ "$mode" == check ]]; then
    python3 -B src/gateway.py saved "$out/blender"
    python3 -B src/readback.py saved "$out/blender"
    python3 -B src/readback.py native "$out/cpu"
    python3 -B src/pulse.py "$out/pulse"
    echo 'COMPLETE check'
    exit 0
fi
if [[ "$mode" == rebuild ]]; then
    python3 -B src/gateway.py fresh "$out/blender"
    python3 -B src/audit.py "$out/blender"
    python3 -B src/readback.py rebuilt "$out/blender"
else
    python3 -B src/gateway.py saved "$out/blender"
    python3 -B src/readback.py saved "$out/blender"
fi
python3 -B src/study.py "$out/blender/contract" "$out/cpu"
python3 -B src/readback.py full "$out/cpu"
mkdir -- "$out/derived"
headless_runner=(blender -b --factory-startup --disable-autoexec)
"${headless_runner[@]}" -t 1 --python-exit-code 1 -P src/tangles.py -- "$out/cpu" "$out/derived/cloth_intersections.csv" |
    tee "$out/derived/tangles.log"
python3 -B src/independent.py "$out/cpu" "$out/blender" "$out/derived" | tee "$out/derived/independent.log"
python3 -B src/pulse.py "$out/pulse"
if [[ "$mode" == film ]]; then
    mkdir -- "$out/stills"
    render_states() {
        local job="$1" threads="$2" program="$3"
        shift 3
        "${headless_runner[@]}" -t "$threads" --python-exit-code 1 -P "src/$program.py" -- "$job" "$@" > "$out/stills/$job.log" 2>&1 ||
            { tail -n 30 "$out/stills/$job.log"; return 1; }
        grep -c '^SHOT ' "$out/stills/$job.log"
    }
    render_states baked 3 film "$out/stills" pin disk_soft disk_firm layers hair hair_calm hair_free layers_off pin_off warp weft
    render_states gray 3 film "$out/stills" pin disk_soft disk_firm layers hair
    render_states native 2 cpu_film "$out/cpu" "$out/stills"
    render_states match 2 cpu_film "$out/cpu" "$out/stills"
    python3 -B src/plates.py "$out/blender" "$out/cpu" "$out/stills" "$out/media"
    python3 -B src/movie.py "$out/stills" "$out/media"
    cp "$out/pulse/13-contact.png" "$out/media/"
fi
echo "COMPLETE $mode"
