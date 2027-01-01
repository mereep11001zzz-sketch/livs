#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cp -r "$here/"{input,third-party,verify_combined.py,verify_r07.py,verify_r09.py,verify_r10.py,verify_r11.py,verify_r12.py,verify_r13.py,verify_los.py,verify_los_r13.py,prior_regression.sh,prior_r09_regression.sh,prior_r10_regression.sh,prior_r11_regression.sh,prior_r12_regression.sh} .
mkdir -p w142-r13 build evidence
cp -r "$here/w142-r13/"{src,prior,CMakeLists.txt,README.md,FX01-original.glb,test.py,standard.txt} w142-r13
m=third-party/meshoptimizer;j=third-party/r13-jolt;a=third-party/r13-route
build(){ g++ -std=c++17 -O2 -I w142-r13/prior/engine/src -I "$m" -I "$j" -I "$a" -I third-party/r12-route -I third-party/r11-route -I third-party/r10-ai w142-r13/src/main.cpp w142-r13/prior/engine/src/{asset.cpp,renderer.cpp} "$m"/{vcacheoptimizer.cpp,indexanalyzer.cpp,indexgenerator.cpp,allocator.cpp} "$a/liblivs_route_r13.a" third-party/r12-route/liblivs_route_r12.a third-party/r11-route/liblivs_route.a third-party/r10-ai/liblivs_ai.a "$j/liblivs_physics_bridge.a" third-party/jolt/libJolt.a -pthread -lcrypto -o "$1"; }
build build/livs_w142_r13
bash prior_r12_regression.sh
for spec in "A-alt78 A-alt78 A-alt78-r13 1 1 1 0 1" "A-alt78 A-stationary A-stationary-r13 1 1 1 0 1" "A-alt78 hidden-moving A-hidden-moving-r13 0 0 1 0 1" "A-alt78 hidden-stationary A-hidden-stationary-r13 0 0 1 0 1" "A-alt78 unknown-block A-unknown-block-r13 0 0 1 0 1" "B-full-test-room B-full-test-room B-full-test-room-r13 1 1 1 0 1";do
 set -- $spec; build/livs_w142_r13 --r13 w142-r13/FX01-original.glb "input/$1.glb" "input/$1-fixture.tsv" "input/$3.txt" - "evidence/$2" "$4" "$5" "$6" "$7" "$8" >/dev/null
done
# Frozen first failure can be independently re-audited, or explicitly rebuilt
# with its actual pre-correction source via LIVS_REPLAY_INITIAL=1.
if [[ "${LIVS_REPLAY_INITIAL:-0}" == 1 ]];then
 cp w142-r13/src/r13.hpp w142-r13/src/r13.final.hpp
 cp "$here/evidence/initial-260-no-scan.hpp" w142-r13/src/r13.hpp
 build build/livs_r13_initial
 mv w142-r13/src/r13.final.hpp w142-r13/src/r13.hpp
 build/livs_r13_initial --r13 w142-r13/FX01-original.glb input/A-alt78.glb input/A-alt78-fixture.tsv input/A-initial-260-r13.txt - evidence/initial-260-no-scan 1 1 1 0 1 >/dev/null
 cmp evidence/initial-260-no-scan/trace.jsonl "$here/evidence/initial-260-no-scan/trace.jsonl"
else cp -r "$here/evidence/initial-260-no-scan" evidence/;fi
for spec in "perf-auto-fixed 0 1 1 0 1" "perf-full-fixed 0 1 1 0 0" "perf-auto-switch 0 1 1 1 1" "perf-full-switch 0 1 1 1 0" "perf-auto-continuous 0 1 1 2 1" "perf-direct-continuous 0 1 1 2 2" "perf-full-continuous 0 1 1 2 0" "validate-continuous-two 1 2 1 2 1" "validate-style 1 1 1 3 1" "validate-low-switch 1 1 0 1 1";do
 set -- $spec; build/livs_w142_r13 --r13 w142-r13/FX01-original.glb input/A-alt78.glb input/A-alt78-fixture.tsv input/A-alt78-r13.txt - "evidence/$1" "$2" "$3" "$4" "$5" "$6" >/dev/null
done
for n in A-alt78 A-stationary hidden-moving hidden-stationary unknown-block initial-260-no-scan;do python verify_los_r13.py "evidence/$n";done
python verify_r13.py
sha256sum -c "$here/replay-evidence.sha256"
