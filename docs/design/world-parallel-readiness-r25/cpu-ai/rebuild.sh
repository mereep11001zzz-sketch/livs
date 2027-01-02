#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
O="${1:-.}";mkdir -p "$O"
g++ -std=c++17 -O2 -fPIC -Wall -Wextra -Wno-misleading-indentation -Werror -c safety_policy.cpp -o "$O/safety_policy.o"
ar rcs "$O/liblivs_safety_r25.a" "$O/safety_policy.o"
g++ -shared -o "$O/liblivs_safety_r25.so" "$O/safety_policy.o"
