#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
O="${1:-.}";mkdir -p "$O"
for f in live_route_r24 shared_slot shared_coop shared_sync grasp_policy carry_policy; do g++ -std=c++17 -O2 -fPIC -Wall -Wextra -Wno-misleading-indentation -Werror -c "$f.cpp" -o "$O/$f.o";done
ar rcs "$O/liblivs_route_r24.a" "$O/live_route_r24.o" "$O/shared_slot.o" "$O/shared_coop.o" "$O/shared_sync.o" "$O/grasp_policy.o" "$O/carry_policy.o"
g++ -shared -o "$O/liblivs_route_r24.so" "$O/live_route_r24.o" "$O/shared_slot.o" "$O/shared_coop.o" "$O/shared_sync.o" "$O/grasp_policy.o" "$O/carry_policy.o"
