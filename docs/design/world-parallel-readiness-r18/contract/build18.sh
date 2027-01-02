#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
a=third-party/r18-route;m=third-party/meshoptimizer;j=third-party/r18-jolt
g++ -std=c++17 -O2 -I w142-r18/prior/engine/src -I "$m" -I "$j" -I "$a" -I third-party/r17-route -I third-party/r16-route -I third-party/r15-route -I third-party/r14-route -I third-party/r13-route -I third-party/r12-route -I third-party/r11-route -I third-party/r10-ai w142-r18/src/main.cpp w142-r18/prior/engine/src/{asset.cpp,renderer.cpp} "$m"/{vcacheoptimizer.cpp,indexanalyzer.cpp,indexgenerator.cpp,allocator.cpp} "$a/liblivs_route_r18.a" third-party/r17-route/liblivs_route_r17.a third-party/r16-route/liblivs_route_r16.a third-party/r15-route/liblivs_route_r15.a third-party/r14-route/liblivs_route_r14.a third-party/r13-route/liblivs_route_r13.a third-party/r12-route/liblivs_route_r12.a third-party/r11-route/liblivs_route.a third-party/r10-ai/liblivs_ai.a "$j/liblivs_physics_bridge.a" third-party/jolt/libJolt.a -pthread -lcrypto -o build/livs_w142_r18
