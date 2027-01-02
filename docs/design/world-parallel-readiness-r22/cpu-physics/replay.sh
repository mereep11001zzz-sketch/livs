#!/bin/bash
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd);tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
cp "$src"/{approach_bridge.cpp,approach_bridge.h,build.sh,verify_approach.py} "$tmp/"
cd "$tmp";bash build.sh;python verify_approach.py
for n in "$src"/results/*;do f=$(basename "$n");cmp "$n" "$tmp/results/$f";sha256sum "$tmp/results/$f";done
for f in liblivs_approach.a liblivs_approach.so approach_bridge.o;do cmp "$src/build/$f" "build/$f";sha256sum "build/$f";done
