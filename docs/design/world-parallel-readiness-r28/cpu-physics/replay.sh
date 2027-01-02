#!/bin/bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cp "$here/"{journal.cpp,r27-reference.cpp,property.cpp,summarize.py} "$tmp"
cd "$tmp"
g++ -O3 -std=c++17 journal.cpp -o journal.bin
g++ -O3 -std=c++17 property.cpp -o property.bin
./journal.bin > journal.csv 2>journal.log
./property.bin > property.log
python summarize.py "$tmp" > summary.log
cmp "$here/DETERMINISTIC.json" DETERMINISTIC.json
cmp "$here/property.log" property.log
cmp "$here/journal.log" journal.log
echo "Exact 27 benchmark trajectories, independent property results, checkpoint suffix, and negatives"
