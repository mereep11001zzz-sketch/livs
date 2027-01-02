#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")" && pwd)"
T="$(mktemp -d)";trap 'rm -rf "$T"' EXIT
g++ -std=c++17 -O3 -ffp-contract=off "$P/active_set.cpp" -o "$T/active_set"
"$T/active_set" > "$T/active-set.csv"
python "$P/summarize.py" "$T"
cmp "$T/DETERMINISTIC-CHECK.json" "$P/DETERMINISTIC-CHECK.json"
echo "36 full-state exact synthetic trials and deterministic checksum projection re-run"
