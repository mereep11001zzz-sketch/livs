#!/bin/bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
cp "$here/"{carry_bridge.cpp,carry_bridge.h,build.sh,explore.py,verify_carry.py,feedback.py} "$tmp/"
bash "$tmp/build.sh"
for f in carry_bridge.o liblivs_carry.a liblivs_carry.so;do cmp "$tmp/build/$f" "$here/build/$f";echo "Exact build $f";done
python "$tmp/verify_carry.py";python "$tmp/feedback.py"
for f in "$here"/results/*;do test -f "$tmp/results/$(basename "$f")";cmp "$f" "$tmp/results/$(basename "$f")";echo "Exact result $(basename "$f")";done
