#!/usr/bin/env bash
# Linux Codex Cloud cross-compiler path. A PE check is not a Windows run.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUT="${1:-$ROOT/.cache/livs-native/win64}"
CC="${LIVS_MINGW_CXX:-x86_64-w64-mingw32-g++}"
command -v "$CC" >/dev/null || {
  printf '%s\n' 'Missing x86_64-w64-mingw32-g++; use preinstalled MinGW or approved cloud Windows CI.' >&2
  exit 2
}
mkdir -p "$OUT"
"$CC" -std=c++17 -O2 -Wall -Wextra -Wpedantic -static -static-libgcc -static-libstdc++ \
  "$ROOT/engine/src/main.cpp" "$ROOT/engine/src/world.cpp" "$ROOT/engine/src/renderer.cpp" "$ROOT/engine/src/asset.cpp" \
  "$ROOT/engine/src/win32.cpp" -luser32 -lgdi32 -o "$OUT/livs_native.exe"
file "$OUT/livs_native.exe" | grep -E 'PE32\+.*x86-64'
printf '%s\n' 'Win64 cross-build only; Windows launch and rendered/interactive tests are separate.'
