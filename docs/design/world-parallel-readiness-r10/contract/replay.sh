#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cp -r "$here/"{input,third-party,verify_combined.py,verify_r07.py,verify_r09.py,verify_r10.py,prior_regression.sh,prior_r09_regression.sh} .
mkdir -p w142-r10 build evidence
cp -r "$here/w142-r10/"{src,prior,CMakeLists.txt,README.md,FX01-original.glb,test.py,standard.txt} w142-r10
m=third-party/meshoptimizer;j=third-party/r10-jolt;a=third-party/r10-ai
g++ -std=c++17 -O2 -I w142-r10/prior/engine/src -I "$m" -I "$j" -I "$a" w142-r10/src/main.cpp w142-r10/prior/engine/src/{asset.cpp,renderer.cpp} "$m"/{vcacheoptimizer.cpp,indexanalyzer.cpp,indexgenerator.cpp,allocator.cpp} "$a/liblivs_ai.a" "$j/liblivs_physics_bridge.a" third-party/jolt/libJolt.a -pthread -lcrypto -o build/livs_w142_r10
bash prior_r09_regression.sh
for spec in "A-alt78 A-alt78 1 A-alt78-r10" "A-alt78 A-fixed 0 A-alt78-r10" "B-full-test-room B-full-test-room 1 B-full-test-room-r10" "A-alt78 initial-greedy 1 A-initial-greedy";do
 set -- $spec; build/livs_w142_r10 --r10 w142-r10/FX01-original.glb "input/$1.glb" "input/$1-fixture.tsv" "input/$4.txt" - "evidence/$2" "$3" >/dev/null
done
python verify_r10.py
sha256sum -c "$here/replay-evidence.sha256"
