#!/usr/bin/env bash
set -euo pipefail
P="$(cd "$(dirname "$0")" && pwd)";T="$(mktemp -d /tmp/r27-e3-replay.XXXXXX)";trap 'rm -rf "$T"' EXIT
g++ -O3 -std=c++17 -Wall -Wextra -Werror "$P/broadphase.cpp" -o "$T/broadphase"
g++ -O3 -std=c++17 -Wall -Wextra -Werror "$P/adaptive.cpp" -o "$T/adaptive"
"$T/broadphase" > "$T/broadphase.csv"; "$T/adaptive" > "$T/adaptive.csv"
python "$P/summarize.py" "$T"; cmp "$T/DETERMINISTIC.json" "$P/DETERMINISTIC.json"
echo 'E3 all 48 research trials deterministic projection exactly reproduced; timing not compared bytewise'
