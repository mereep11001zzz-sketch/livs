#!/bin/bash
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd);tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
cp "$src"/{bodyload_bridge.cpp,bodyload_bridge.h,build.sh,verify_bodyload.py} "$tmp/"
cd "$tmp";bash build.sh;python verify_bodyload.py
for n in "$src"/results/*;do f=$(basename "$n");cmp "$n" "$tmp/results/$f";sha256sum "$tmp/results/$f";done
for f in liblivs_bodyload.a liblivs_bodyload.so bodyload_bridge.o;do cmp "$src/build/$f" "build/$f";sha256sum "build/$f";done
