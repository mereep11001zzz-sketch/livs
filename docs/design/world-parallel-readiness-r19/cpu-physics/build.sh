#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root="${OSS_ROOT:-$(realpath ../../oss-acquisition-r01)}"
up="$root/git-metadata/jrouwe__JoltPhysics"
lib="$root/build/jolt-cpu/libJolt.a"
mkdir -p build
g++ -O3 -DNDEBUG -std=c++17 -fno-rtti -fno-exceptions -ffp-contract=fast -mavx2 -mbmi -mpopcnt -mlzcnt -mf16c -mfma -mfpmath=sse -pthread \
-DJPH_DEBUG_RENDERER -DJPH_OBJECT_LAYER_BITS=16 -DJPH_OBJECT_STREAM -DJPH_PROFILE_ENABLED -DJPH_USE_AVX -DJPH_USE_AVX2 -DJPH_USE_CPU_COMPUTE -DJPH_USE_F16C -DJPH_USE_FMADD -DJPH_USE_LZCNT -DJPH_USE_SSE4_1 -DJPH_USE_SSE4_2 -DJPH_USE_TZCNT \
-I"$up" -c physics_bridge.cpp -o build/physics_bridge.o
ar rcs build/liblivs_physics_bridge.a build/physics_bridge.o
if test -f probe.cpp; then g++ -O2 -std=c++17 -pthread probe.cpp build/liblivs_physics_bridge.a "$lib" -o build/probe; fi
if test -f native_probe.cpp; then g++ -O2 -std=c++17 -pthread native_probe.cpp build/liblivs_physics_bridge.a "$lib" -o build/native_probe; fi
if test -f schedule_probe.cpp; then g++ -O2 -std=c++17 -pthread schedule_probe.cpp build/liblivs_physics_bridge.a "$lib" -o build/schedule_probe; fi
if test -f geometry_probe.cpp; then g++ -O2 -std=c++17 -pthread geometry_probe.cpp build/liblivs_physics_bridge.a "$lib" -o build/geometry_probe; fi
