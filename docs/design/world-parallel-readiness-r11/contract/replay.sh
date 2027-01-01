#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cp -r "$here/"{input,third-party,verify_combined.py,verify_r07.py,verify_r09.py,verify_r10.py,verify_r11.py,prior_regression.sh,prior_r09_regression.sh,prior_r10_regression.sh} .
mkdir -p w142-r11 build evidence
cp -r "$here/w142-r11/"{src,prior,CMakeLists.txt,README.md,FX01-original.glb,test.py,standard.txt} w142-r11
m=third-party/meshoptimizer;j=third-party/r11-jolt;a=third-party/r11-route
g++ -std=c++17 -O2 -I w142-r11/prior/engine/src -I "$m" -I "$j" -I "$a" -I third-party/r10-ai w142-r11/src/main.cpp w142-r11/prior/engine/src/{asset.cpp,renderer.cpp} "$m"/{vcacheoptimizer.cpp,indexanalyzer.cpp,indexgenerator.cpp,allocator.cpp} "$a/liblivs_route.a" third-party/r10-ai/liblivs_ai.a "$j/liblivs_physics_bridge.a" third-party/jolt/libJolt.a -pthread -lcrypto -o build/livs_w142_r11
bash prior_r10_regression.sh
for spec in "A-alt78 A-provisional 1 1 1 0 1" "A-alt78 A-alt78 1 1 1 0 1" "B-full-test-room B-full-test-room 1 1 1 0 1" "A-alt78 perf-one 0 1 1 0 1" "A-alt78 perf-two 0 2 1 0 1" "A-alt78 perf-low 0 1 0 0 1" "A-alt78 perf-switch 0 1 1 1 1" "A-alt78 perf-continuous 0 1 1 2 1" "A-alt78 perf-full 0 1 1 0 0" "A-alt78 perf-full-switch 0 1 1 1 0" "A-alt78 perf-full-continuous 0 1 1 2 0" "A-alt78 validate-low-switch 1 1 0 1 1";do
 set -- $spec; build/livs_w142_r11 --r11 w142-r11/FX01-original.glb "input/$1.glb" "input/$1-fixture.tsv" "input/$1-r11.txt" - "evidence/$2" "$3" "$4" "$5" "$6" "$7" >/dev/null
done
python verify_r11.py
sha256sum -c "$here/replay-evidence.sha256"
