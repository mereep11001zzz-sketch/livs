#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
O="${1:-.}";mkdir -p "$O"
g++ -std=c++17 -O2 -fPIC -Wall -Wextra -Wno-misleading-indentation -Werror -c gate_policy.cpp -o "$O/gate_policy.o"
ar rcs "$O/liblivs_gate_r26.a" "$O/gate_policy.o"
g++ -shared -o "$O/liblivs_gate_r26.so" "$O/gate_policy.o"
