#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
g++ -std=c++17 -O2 -ffp-contract=off -fPIC -Wall -Wextra -c carry_bridge.cpp -o build/carry_bridge.o
ar rcsD build/liblivs_carry.a build/carry_bridge.o
g++ -shared build/carry_bridge.o -o build/liblivs_carry.so
