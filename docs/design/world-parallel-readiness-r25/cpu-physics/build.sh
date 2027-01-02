#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
g++ -std=c++17 -O2 -ffp-contract=off -fPIC -Wall -Wextra -c safety_bridge.cpp -o build/safety_bridge.o
ar rcsD build/liblivs_safety.a build/safety_bridge.o
g++ -shared build/safety_bridge.o -o build/liblivs_safety.so
