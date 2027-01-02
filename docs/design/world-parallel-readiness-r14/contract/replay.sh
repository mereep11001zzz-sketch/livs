#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cp -r "$here/"{input,third-party,legacy-evidence,verify_combined.py,verify_r07.py,verify_r09.py,verify_r10.py,verify_r11.py,verify_r12.py,verify_r13.py,verify_r14.py,verify_los.py,verify_los_r13.py,verify_los_r14.py,prior_regression.sh,prior_r09_regression.sh,prior_r10_regression.sh,prior_r11_regression.sh,prior_r12_regression.sh,prior_r13_regression.sh} .
mkdir -p w142-r14 build evidence
cp -r "$here/w142-r14/"{src,prior,CMakeLists.txt,README.md,FX01-original.glb,test.py,standard.txt} w142-r14
m=third-party/meshoptimizer;j=third-party/r13-jolt;a=third-party/r14-route
g++ -std=c++17 -O2 -I w142-r14/prior/engine/src -I "$m" -I "$j" -I "$a" -I third-party/r13-route -I third-party/r12-route -I third-party/r11-route -I third-party/r10-ai w142-r14/src/main.cpp w142-r14/prior/engine/src/{asset.cpp,renderer.cpp} "$m"/{vcacheoptimizer.cpp,indexanalyzer.cpp,indexgenerator.cpp,allocator.cpp} "$a/liblivs_route_r14.a" third-party/r13-route/liblivs_route_r13.a third-party/r12-route/liblivs_route_r12.a third-party/r11-route/liblivs_route.a third-party/r10-ai/liblivs_ai.a "$j/liblivs_physics_bridge.a" third-party/jolt/libJolt.a -pthread -lcrypto -o build/livs_w142_r14
bash prior_r13_regression.sh
for spec in "A-alt78 A-alt78 A-alt78-r14 1 1 1 0 1" "A-alt78 A-hidden A-hidden-r14 1 1 1 0 1" "A-alt78 A-blocked A-blocked-r14 1 1 1 0 1" "A-alt78 A-expired A-expired-r14 0 0 1 0 1" "A-alt78 A-permission A-permission-r14 0 0 1 0 1" "A-alt78 A-no-progress A-no-progress-r14 0 0 1 0 1" "B-full-test-room B-full-test-room B-full-test-room-r14 1 1 1 0 1";do
 set -- $spec; build/livs_w142_r14 --r14 w142-r14/FX01-original.glb "input/$1.glb" "input/$1-fixture.tsv" "input/$3.txt" - "evidence/$2" "$4" "$5" "$6" "$7" "$8" >/dev/null
done
for spec in "perf-auto-fixed 0 1 1 0 1" "perf-full-fixed 0 1 1 0 0" "perf-auto-switch 0 1 1 1 1" "perf-full-switch 0 1 1 1 0" "perf-auto-continuous 0 1 1 2 1" "perf-direct-continuous 0 1 1 2 2" "perf-full-continuous 0 1 1 2 0" "validate-continuous-two 1 2 1 2 1" "validate-style 1 1 1 3 1" "validate-low-switch 1 1 0 1 1";do
 set -- $spec; build/livs_w142_r14 --r14 w142-r14/FX01-original.glb input/A-alt78.glb input/A-alt78-fixture.tsv input/A-alt78-r14.txt - "evidence/$1" "$2" "$3" "$4" "$5" "$6" >/dev/null
done
for n in A-alt78 A-hidden A-blocked A-expired A-permission A-no-progress;do python verify_los_r14.py "evidence/$n";done
python verify_r14.py
sha256sum -c "$here/replay-evidence.sha256"
