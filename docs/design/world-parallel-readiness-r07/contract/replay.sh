#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cp -r "$here/input" "$here/verify.py" .
mkdir -p w142-candidate build evidence
cp -r "$here/w142-candidate/"{src,prior,CMakeLists.txt,README.md,FX01-original.glb,test.py,standard.txt} w142-candidate
g++ -std=c++17 -O2 -I w142-candidate/prior/engine/src w142-candidate/src/main.cpp w142-candidate/prior/engine/src/asset.cpp w142-candidate/prior/engine/src/renderer.cpp -lcrypto -o build/livs_w142_r07
mkdir -p w142-candidate/build
cp build/livs_w142_r07 w142-candidate/build/livs_block
python w142-candidate/test.py
for layout in A-alt78 B-full-test-room; do
  for kind in probes walk; do
    build/livs_w142_r07 --fixture-registry "input/$layout.glb" "input/$layout-fixture.tsv" "input/$layout-contact-$kind.txt" - "evidence/$layout-$kind" >/dev/null
  done
done
python verify.py
sha256sum -c "$here/replay-evidence.sha256"
