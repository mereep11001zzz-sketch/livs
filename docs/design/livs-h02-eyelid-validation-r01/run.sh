#!/usr/bin/env bash
# H02 CPU reproduction, dependencies already installed. Never write a source file.
set -euo pipefail
umask 077
if test "$#" -lt 1; then
    echo 'bash run.sh <absent-directory> [verify|regenerate|blink|full]' >&2
    exit 2
fi
out=$(realpath -m -- "$1")
mode=${2:-verify}
case "$mode" in verify|regenerate|blink|full) ;; *) echo 'Unknown mode' >&2; exit 2;; esac
cd "$(dirname "$0")"
case "$out/" in "$PWD/"*) echo 'Use a new directory outside the study' >&2; exit 2;; esac
test ! -e "$out" && test ! -L "$out" || { echo 'An unused directory is required' >&2; exit 2; }
mkdir -p "$out"/{tmp,cache,config,extensions,logs}
export TMPDIR="$out/tmp" BLENDER_USER_CONFIG="$out/config" BLENDER_USER_EXTENSIONS="$out/extensions"
export XDG_CACHE_HOME="$out/cache" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
unset PYTHONOPTIMIZE
sha256sum -c --quiet SHA256SUMS
echo "SHA256 $(wc -l < SHA256SUMS) matched"
python3 src/verify.py
python3 src/media_check.py
bash src/probe.sh > "$out/logs/probe.log"
head -n 11 "$out/logs/probe.log"
blender_job() {
    local log="$out/logs/$1.log" script="$2"
    shift 2
    echo "BEGIN $script $*"
    if ! blender --background --factory-startup --disable-autoexec --threads 4 --python-exit-code 1 \
            --python "src/$script.py" -- "$@" > "$log" 2>&1; then
        tail -n 30 "$log" >&2
        return 1
    fi
    grep -E '^(MATCH|TOTAL|PEAK_RSS|REOPEN|ACTION|DETAILS|EXPOSE|PROJECT|EDIT |SLICES|CLAY|TONE |GLOBE |OBSERVATIONS|ATTRIBUTES|ALERT|FLAG)' "$log" | tail -n 4 || true
}
if test "$mode" = blink; then
    source src/blink.sh
    echo 'H02 blink OK'
    exit 0
fi
cases=(base mono partial narrow wide fan one mix)
blender_job clay clay_check "$out/clay.csv"
blender_job read recheck "$PWD" "$out/read"
blender_job again details "$PWD" "$out/read"
blender_job tone-check tone "$PWD" "$out/read/tone" verify "$PWD/tone"
blender_job action-check action "$PWD" "$out/read/action" "$PWD/action"
if test "$mode" = verify; then echo 'H02 VERIFY OK'; exit 0; fi
fresh="$out/fresh"
mkdir -p "$fresh"
blender_job new studio "$fresh/originals" orig --cases "${cases[@]}"
blender_job finish groom "$fresh/originals" "$fresh/focus"
blender_job transfer action "$fresh" "$fresh/action"
for table in action/{links,fixed,registration}.csv action/*-manifest.json; do
    cmp "$table" "$fresh/$table"
done
blender_job close release "$fresh/focus" "$fresh/release"
blender_job glide release "$fresh/focus" "$fresh/glide" glide
blender_job hood hood "$fresh/originals" "$fresh/partial"
blender_job rebuilt recheck "$fresh" "$out/rebuilt"
blender_job static details "$fresh" "$fresh" rebuild
blender_job tone-new tone "$fresh" "$fresh/tone" regenerate
blender_job ties docks "$fresh" "$out/docks.csv"
cmp "$out/docks.csv" data/docks.csv
blender_job neutral studio "$out/images" expose --source "$fresh/originals" --shots front detail
blender_job closed studio "$out/images" expose --source "$fresh/release" --cases mono --shots front --frames 14 --samples 12 --res 640 304
blender_job edit edit "$out/edits"
blender_job lod lod "$out/lod.csv"
python3 src/verify.py "$out"
if test "$mode" = full; then
    source src/full.sh
    source src/blink.sh
fi
echo "H02 $mode OK"
