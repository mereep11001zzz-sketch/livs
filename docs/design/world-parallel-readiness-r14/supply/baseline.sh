#!/bin/sh
set -eu
cd "$(dirname "$0")"
# matched D8 6h baseline: R13 unchanged 16-section input
g++ -O3 -std=c++17 cached_route.cpp -o baseline-native
for k in N06-SOUTH-30 N03-LOCAL-UNION; do
 ./baseline-native "../../parallel-r13/supply/$k-D8-mid-curve16.tsv" "$k-D8-legacy-6h.tsv" - 4 0 2
done
rm baseline-native
