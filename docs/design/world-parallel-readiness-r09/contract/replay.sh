#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cp -r "$here/"{input,third-party,verify_combined.py,verify_r07.py,verify_r09.py,prior_regression.sh} .
mkdir -p w142-r09 build evidence
cp -r "$here/w142-r09/"{src,prior,CMakeLists.txt,README.md,FX01-original.glb,test.py,standard.txt} w142-r09
m=third-party/meshoptimizer;j=third-party/jolt
g++ -std=c++17 -O2 -I w142-r09/prior/engine/src -I "$m" -I "$j" w142-r09/src/main.cpp w142-r09/prior/engine/src/{asset.cpp,renderer.cpp} "$m"/{vcacheoptimizer.cpp,indexanalyzer.cpp,indexgenerator.cpp,allocator.cpp} "$j/liblivs_physics_bridge.a" "$j/libJolt.a" -pthread -lcrypto -o build/livs_w142_r09
bash prior_regression.sh
for layout in A-alt78 B-full-test-room;do
 build/livs_w142_r09 --r09 w142-r09/FX01-original.glb "input/$layout.glb" "input/$layout-fixture.tsv" "input/$layout-r09.txt" - "evidence/$layout" 0 input/e1/W142-A-decision.tsv input/e1/W142-A-model.json input/e1/W142-A-observation.json input/e1/trust.tsv >/dev/null
done
python verify_r09.py
sha256sum -c "$here/replay-evidence.sha256"
