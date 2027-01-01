#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python engine_acquire.py
mkdir -p build-engine
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic engine-source/engine/src/{main,world,renderer,asset}.cpp -o build-engine/livs_native
build-engine/livs_native --self-test
build-engine/livs_native --render build-engine/native-preview.ppm
for v in A-alt78 B-full-test-room; do build-engine/livs_native --inspect-glb ../../parallel-r05/root/"$v".glb; done
build-engine/livs_native --render-glb engine-source/engine/fixtures/NativeSyntheticM-M01.glb engine-source/engine/fixtures/NativeSyntheticF-F01.glb build-engine/native-skins.ppm
if build-engine/livs_native --render-glb ../../parallel-r05/root/A-alt78.glb ../../parallel-r05/root/B-full-test-room.glb build-engine/not-supported.ppm; then echo 'unexpected static actor acceptance';exit 1; fi
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic fixture_headless.cpp engine-source/engine/src/asset.cpp -o build-engine/fixture_headless
for v in A-alt78 B-full-test-room; do build-engine/fixture_headless ../../parallel-r05/root/"$v".glb "$v"-native-bounds.tsv "$v"-native.ppm; done
python engine_validate.py
sha256sum -c engine-replay-before.sha256
