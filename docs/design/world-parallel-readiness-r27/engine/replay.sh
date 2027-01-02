#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
export R26_BASE="$(cd "${R26_BASE:-$here/../../parallel-r26/engine}" && pwd)"
python "$here/verify_reference.py" "$R26_BASE"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp -r "$here/"{src,input,third-party,build27.sh,run27.sh,verify.py,verify_extra.py,verify_legacy.py,verify_reference.py} "$tmp/"
mkdir -p "$tmp/build" "$tmp/independent"
bash "$tmp/third-party/r27-sched/rebuild.sh" "$tmp/independent"
cmp "$tmp/independent/liblivs_sched_r27.a" "$tmp/third-party/r27-sched/liblivs_sched_r27.a"
bash "$tmp/build27.sh"
cmp "$tmp/build/livs_w142_r27" "$here/build/livs_w142_r27"
bash "$tmp/run27.sh" "$tmp/results"
(cd "$tmp/results"; sha256sum -c "$here/replay-evidence.sha256")
