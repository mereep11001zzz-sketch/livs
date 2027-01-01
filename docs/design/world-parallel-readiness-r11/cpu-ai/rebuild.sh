#!/bin/sh
set -eu
src="$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)"
out="${1:?usage: rebuild.sh OUT_DIR}"
mkdir -p "$out"
g++ -std=c++17 -Wall -Wextra -Werror -O2 -fPIC -c "$src/live_route.cpp" -o "$out/live_route.o"
ar rcs "$out/liblivs_route.a" "$out/live_route.o"
g++ -shared -o "$out/liblivs_route.so" "$out/live_route.o"
g++ -std=c++17 -Wall -Wextra -Werror -O2 "$src/direct_bench.cpp" "$out/liblivs_route.a" -o "$out/direct_bench"
