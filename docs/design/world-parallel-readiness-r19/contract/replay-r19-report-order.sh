#!/bin/bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cp -r "$here/input" .
mkdir -p build evidence w142-r19
cp "$here/build/livs_w142_r19" build/
cp "$here/w142-r19/FX01-original.glb" w142-r19/
cp "$here/"{run19.sh,verify_r19.py} .
bash run19.sh
# Older results independently verified byte exact by first full clean replay.
grep -E '  evidence/(A-main19/|A-contention19/|A-important19/|A-cross19/|A-cross-uncontrolled19/|B-other19/|r19-)' "$here/replay-evidence.sha256" |sha256sum -c -
