#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
g++ -O2 -std=c++17 -Wall -Wextra -fPIC -ffp-contract=off -c bodyload_bridge.cpp -o build/bodyload_bridge.o
ar rcs build/liblivs_bodyload.a build/bodyload_bridge.o
g++ -shared build/bodyload_bridge.o -o build/liblivs_bodyload.so
