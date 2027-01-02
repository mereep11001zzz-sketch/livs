#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
g++ -O2 -std=c++17 -Wall -Wextra -fPIC -ffp-contract=off -c approach_bridge.cpp -o build/approach_bridge.o
ar rcs build/liblivs_approach.a build/approach_bridge.o
g++ -shared build/approach_bridge.o -o build/liblivs_approach.so
