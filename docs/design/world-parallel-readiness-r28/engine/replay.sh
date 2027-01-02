#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
export R27_BASE="$(cd "${R27_BASE:-$here/../../parallel-r27/engine}" && pwd)"
export R26_BASE="$(cd "${R26_BASE:-$here/../../parallel-r26/engine}" && pwd)"
python "$here/verify_reference.py" "$R27_BASE" "$R26_BASE"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp -r "$here/"{src,input,third-party,build28.sh,run28.sh,verify.py,verify_reference.py} "$tmp/"
mkdir -p "$tmp/build" "$tmp/independent"
bash "$tmp/third-party/r28-release/rebuild_release.sh" "$tmp/independent"
cmp "$tmp/independent/liblivs_release_r28.a" "$tmp/third-party/r28-release/liblivs_release_r28.a"
bash "$tmp/build28.sh"
cmp "$tmp/build/livs_w142_r28" "$here/build/livs_w142_r28"
bash "$tmp/run28.sh" "$tmp/results"
(cd "$tmp/results"; sha256sum -c "$here/replay-evidence.sha256")
