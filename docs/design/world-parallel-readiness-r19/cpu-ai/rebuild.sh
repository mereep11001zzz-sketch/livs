#!/bin/sh
set -eu
src="$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)";out="${1:?usage: rebuild.sh OUT_DIR}";mkdir -p "$out"
for f in live_route_r19 shared_slot;do g++ -std=c++17 -Wall -Wextra -Wno-misleading-indentation -Werror -O2 -fPIC -c "$src/$f.cpp" -o "$out/$f.o";done
ar rcs "$out/liblivs_route_r19.a" "$out/live_route_r19.o" "$out/shared_slot.o"
g++ -shared -o "$out/liblivs_route_r19.so" "$out/live_route_r19.o" "$out/shared_slot.o"
