#!/usr/bin/env bash
# Standalone native skin/import smoke; no Godot/UE or private artwork.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUT="${1:-$(mktemp -d)}"
mkdir -p -- "$OUT"
OUT="$(cd "$OUT" && pwd -P)"
for name in build native-characters.ppm native-character.log invalid.glb; do
  if [[ -e "$OUT/$name" || -L "$OUT/$name" ]]; then
    echo "Choose a fresh output directory: $OUT/$name exists." >&2; exit 2
  fi
done
m="$ROOT/engine/fixtures/NativeSyntheticM-M01.glb"
f="$ROOT/engine/fixtures/NativeSyntheticF-F01.glb"
"${PYTHON:-python3}" -B "$ROOT/tools/cloud/art/check_native_people.py" "$ROOT/engine/fixtures"
bash "$ROOT/tools/cloud/native-build.sh" "$OUT/build"
binary="$(cat "$OUT/build/binary-path.txt")"
exe="$OUT/build/$binary"
"$exe" --inspect-glb "$m" | tee "$OUT/native-character.log"
"$exe" --inspect-glb "$f" | tee -a "$OUT/native-character.log"
"$exe" --render-glb "$m" "$f" "$OUT/native-characters.ppm" | tee -a "$OUT/native-character.log"
printf 'unusable glb' > "$OUT/invalid.glb"
if "$exe" --inspect-glb "$OUT/invalid.glb"; then
  echo 'Invalid asset unexpectedly accepted.' >&2; exit 1
fi
printf 'Native skin evidence: %s\n' "$OUT"
