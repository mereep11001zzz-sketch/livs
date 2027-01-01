#!/bin/sh
set -eu
src="$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)"
out="${1:?usage: rebuild.sh OUT_DIR}"
mkdir -p "$out"
g++ -std=c++17 -Wall -Wextra -Werror -O2 -fPIC -c "$src/live_ai.cpp" -o "$out/live_ai.o"
ar rcs "$out/liblivs_ai.a" "$out/live_ai.o"
g++ -shared -o "$out/liblivs_ai.so" "$out/live_ai.o"
g++ -std=c++17 -Wall -Wextra -Werror -O2 "$src/direct_probe.cpp" "$out/liblivs_ai.a" -o "$out/direct_probe"
"$out/direct_probe"
