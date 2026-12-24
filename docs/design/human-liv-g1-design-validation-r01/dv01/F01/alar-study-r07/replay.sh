#!/usr/bin/env bash
# Rebuild into a new folder. No Git or saved scene is modified.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
root="$(cd "$(dirname "$0")" && pwd)"
f="$(cd "$1" && pwd)"
native="$(realpath "$2")"
target="$3"
older=()
images="$(realpath "${CAPTURE_ROOT:-$root}")"
if [[ $# -eq 4 ]]; then older=(--prior "$(realpath "$4")"); fi
mkdir "$target"
cp "$root"/{fold.py,capture.py,profile.py,verify.py,compare.py,views.json} "$target/"
cd "$target"
export TMPDIR="$PWD"
export MPLCONFIGDIR="$PWD/mpl"
art="$f/../../../human-liv-baseline-r03/approved-F01-face-crop.png"
baseimg="$f/r06/renders/1-art_head.png"
python3 fold.py "$native" A B C D
python3 profile.py "$native" "$f/r06/cameras.json" base >profile.log
for key in A B C D; do
    python3 profile.py "$native" "$f/r06/cameras.json" "$key" --layer "$key/delta.npz" >"$key/profile.log"
done
render_alar_frame() {
    env -u PYTHONPATH blender -b --factory-startup --disable-autoexec -t 2 "$f/source.blend" --python-exit-code 1 -P capture.py -- "$f" "$@"
}
if [[ ${REUSE_CAPTURES:-0} == 1 ]]; then
    # Numeric replay needs only the matched full D frame. Check any
    # preserved base/D supplementary pairs present in the same archive.
    cp "$images/D/s-art_head.png" D/
    for view in s-alar cm-oblique cm-front s-high cm-alar s-side; do
        if [[ -f "$images/base/$view.png" && -f "$images/D/$view.png" ]]; then
            cp "$images/base/$view.png" base/
            cp "$images/D/$view.png" D/
        fi
    done
else
    render_alar_frame base A B C D --views s-alar cm-oblique --samples 14
    render_alar_frame base D --views cm-front s-high --samples 14
    render_alar_frame base D --views cm-alar s-side --samples 18
    render_alar_frame D --views s-art_head --samples 48
fi
python3 compare.py "$art" "$baseimg" reportAB base A B
python3 compare.py "$art" "$baseimg" reportC base A C
python3 compare.py "$art" "$baseimg" reportD base C D
python3 compare.py "$art" "$baseimg" reportFinal base D --trial-image D/s-art_head.png
python3 verify.py "$f" "$native" "${older[@]}"
