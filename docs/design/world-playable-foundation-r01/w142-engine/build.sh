#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p build
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic -Iprior/engine/src src/main.cpp prior/engine/src/asset.cpp prior/engine/src/renderer.cpp -lcrypto -o build/livs_block
