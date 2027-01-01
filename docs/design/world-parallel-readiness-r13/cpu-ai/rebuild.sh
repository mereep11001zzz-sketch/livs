#!/bin/sh
set -eu
src="$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)"
out="${1:?usage: rebuild.sh OUT_DIR}"
mkdir -p "$out"
g++ -std=c++17 -Wall -Wextra -Werror -O2 -fPIC -c "$src/live_route_r13.cpp" -o "$out/live_route_r13.o"
ar rcs "$out/liblivs_route_r13.a" "$out/live_route_r13.o"
g++ -shared -o "$out/liblivs_route_r13.so" "$out/live_route_r13.o"
