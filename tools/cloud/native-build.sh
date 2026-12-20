#!/usr/bin/env bash
# Read-only source, no downloads, game engine, personal saves or paid GPU.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PYTHON="${PYTHON:-python3}"
command -v "$PYTHON" >/dev/null || { echo 'Python 3 is required for the evidence receipt.' >&2; exit 2; }
if [[ $# -gt 1 ]]; then echo 'Usage: native-build.sh [fresh-output-directory]' >&2; exit 2; fi
if [[ $# -eq 1 ]]; then
  OUT="$1"
  if [[ -e "$OUT" || -L "$OUT" ]]; then
    echo "Use a fresh output directory: $OUT" >&2
    exit 2
  fi
  mkdir -p -- "$(dirname -- "$OUT")"
  mkdir -- "$OUT"
else
  OUT="$(mktemp -d)"
fi
OUT="$(cd "$OUT" && pwd -P)"
mkdir -- "$OUT/logs"
: > "$OUT/stages.tsv"

MODE="${LIVS_NATIVE_BUILD_SYSTEM:-auto}"
if [[ "$MODE" == auto ]]; then
  if command -v cmake >/dev/null && command -v ctest >/dev/null; then
    MODE=cmake
  else
    MODE=direct
  fi
fi
CXX_CMD="${CXX:-g++}"
receipt() {
  local code=$?
  trap - EXIT
  "$PYTHON" -B "$ROOT/tools/cloud/native-evidence.py" "$ROOT" "$OUT" "$MODE" "$code" || {
    echo 'Could not record native build evidence.' >&2; exit 1;
  }
  exit "$code"
}
trap receipt EXIT

stage() {
  local label="$1" code=0
  shift
  "$@" > "$OUT/logs/$label.log" 2>&1 || code=$?
  printf '%s\t%s\n' "$label" "$code" >> "$OUT/stages.tsv"
  cat -- "$OUT/logs/$label.log"
  return "$code"
}
case "$MODE" in
  cmake)
    stage cmake-version cmake --version
    stage configure cmake -S "$ROOT/engine" -B "$OUT/cmake" -DCMAKE_BUILD_TYPE=Release
    stage compile cmake --build "$OUT/cmake" --config Release --parallel
    stage ctest ctest --test-dir "$OUT/cmake" -C Release --output-on-failure
    EXE="$OUT/cmake/livs_native"
    if [[ ! -x "$EXE" && -x "$OUT/cmake/Release/livs_native.exe" ]]; then
      EXE="$OUT/cmake/Release/livs_native.exe"
    elif [[ ! -x "$EXE" && -x "$OUT/cmake/livs_native.exe" ]]; then
      EXE="$OUT/cmake/livs_native.exe"
    fi
    ;;
  direct)
    stage compiler-version "$CXX_CMD" --version
    stage compile "$CXX_CMD" -std=c++17 -O2 -Wall -Wextra -Wpedantic \
      "$ROOT/engine/src/main.cpp" "$ROOT/engine/src/world.cpp" "$ROOT/engine/src/renderer.cpp" "$ROOT/engine/src/asset.cpp" \
      -o "$OUT/livs_native"
    EXE="$OUT/livs_native"
    ;;
  *) echo 'LIVS_NATIVE_BUILD_SYSTEM must be auto, cmake, or direct.' >&2; exit 2;;
esac

printf '%s\n' "${EXE#"$OUT/"}" > "$OUT/binary-path.txt"
stage runtime-self-test "$EXE" --self-test
stage render "$EXE" --render "$OUT/native-preview.ppm"
stage disk-save "$EXE" --save-roundtrip "$OUT/world.save"
stage benchmark "$EXE" --benchmark
printf 'Preview: %s\nSave round-trip: %s\nEvidence: %s\n' \
  "$OUT/native-preview.ppm" "$OUT/world.save" "$OUT/native-evidence.json"
