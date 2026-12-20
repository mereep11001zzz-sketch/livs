#!/usr/bin/env bash
# No installs, network, external game engine, personal saves or paid GPU needed.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUT="${1:-$ROOT/.cache/livs-native/build}"
if command -v cmake >/dev/null && command -v ctest >/dev/null; then
  cmake -S "$ROOT/engine" -B "$OUT" -DCMAKE_BUILD_TYPE=Release
  cmake --build "$OUT" --config Release --parallel
  ctest --test-dir "$OUT" -C Release --output-on-failure
else
  mkdir -p "$OUT"
  "${CXX:-g++}" -std=c++17 -O2 -Wall -Wextra -Wpedantic \
    "$ROOT/engine/src/main.cpp" "$ROOT/engine/src/world.cpp" "$ROOT/engine/src/renderer.cpp" \
    -o "$OUT/livs_native"
  "$OUT/livs_native" --self-test
  "$OUT/livs_native" --render "$OUT/native-preview.ppm"
fi
EXE="$OUT/livs_native"
if [[ ! -x "$EXE" && -x "$OUT/Release/livs_native.exe" ]]; then
  EXE="$OUT/Release/livs_native.exe"
elif [[ ! -x "$EXE" && -x "$OUT/livs_native.exe" ]]; then
  EXE="$OUT/livs_native.exe"
fi
SCRATCH="$(mktemp -d)"
"$EXE" --save-roundtrip "$SCRATCH/world.save"
printf 'Preview: %s\nSave round-trip: %s\n' "$OUT/native-preview.ppm" "$SCRATCH/world.save"
