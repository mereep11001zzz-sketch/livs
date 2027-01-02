#!/bin/bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
cp "$here/"{safety_bridge.cpp,safety_bridge.h,build.sh,explore.py,verify_safety.py} "$tmp/"
bash "$tmp/build.sh"
for f in safety_bridge.o liblivs_safety.a liblivs_safety.so;do cmp "$tmp/build/$f" "$here/build/$f";echo "Exact build $f";done
python "$tmp/verify_safety.py"
for f in "$here"/results/*;do test -f "$tmp/results/$(basename "$f")";cmp "$f" "$tmp/results/$(basename "$f")";echo "Exact result $(basename "$f")";done
