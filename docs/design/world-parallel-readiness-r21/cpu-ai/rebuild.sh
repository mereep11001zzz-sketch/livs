#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
O="${1:-.}";mkdir -p "$O"
for f in live_route_r21 shared_slot shared_coop shared_sync; do g++ -std=c++17 -O2 -fPIC -Wall -Wextra -Wno-misleading-indentation -Werror -c "$f.cpp" -o "$O/$f.o";done
ar rcs "$O/liblivs_route_r21.a" "$O/live_route_r21.o" "$O/shared_slot.o" "$O/shared_coop.o" "$O/shared_sync.o"
g++ -shared -o "$O/liblivs_route_r21.so" "$O/live_route_r21.o" "$O/shared_slot.o" "$O/shared_coop.o" "$O/shared_sync.o"
