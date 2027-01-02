#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
g++ -O2 -std=c++17 -Wall -Wextra -fPIC -ffp-contract=off -c support_bridge.cpp -o build/support_bridge.o
ar rcs build/liblivs_support.a build/support_bridge.o
g++ -shared build/support_bridge.o -o build/liblivs_support.so
