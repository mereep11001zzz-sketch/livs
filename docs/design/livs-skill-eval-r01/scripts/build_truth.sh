#!/usr/bin/env bash
# Generate into fresh directories only. 'candidate' is purposely not an option.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$(realpath -m "$1")
test ! -e "$root"
mkdir -p "$root"
export BLENDER_USER_CONFIG="$root/config" BLENDER_USER_EXTENSIONS="$root/extensions"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
blender_job() {
    local label=$1
    shift
    blender -b --factory-startup --threads 4 --disable-autoexec --python-exit-code 1 "$@" 2>&1 |
        sed "s|$root|<run>|g" > "$root/$label.txt" || { tail -30 "$root/$label.txt"; return 1; }
    grep -E '^CREATE|^READBACK|^CAPTURE|^VIEW|^ERROR|^Time:|^Blender [0-9]|^Blender quit' "$root/$label.txt"
}
blender_job create --python scripts/fixture.py -- create "$root"
blender_job reopen "$root/s01.blend" --python scripts/fixture.py -- reopen "$root"
blender_job known "$root/s01.blend" --python inputs/form/capture.py -- "$root/public"
cmp "$root/mesh.json" "$root/public/mesh.json"
blender_job secret --python scripts/fixture.py -- hidden "$root"
python3 scripts/check_exchange.py "$root"
