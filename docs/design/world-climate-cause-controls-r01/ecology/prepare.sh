#!/usr/bin/env bash
set -euo pipefail
REPO="$1"; OUT="$2"; S=8b298edab8733e044cf81ce68df84f2ab5e67f0c; mkdir -p "$OUT"; 
for f in world-biomes-r01/build-biomes.py world-soil-r01/build-soil.py world-resources-r01/build-resources.py world-soil-r01/soil-review.json world-biomes-r01/biome-review.json world-resources-r01/resource-review.json world-coastline-repair-r01/global/combined-land-topology.npz world-177-natural-review-r01/ledger/territorial-allocation-candidate.npz world-restored-region-comparison-r01/terrain/terrain-C-patch.npz world-elevation-r01/elevation-candidate.npz world-minashiro-r01/island-patch.npz world-parallel-r01/recovery-manifest.json world-geography-structure-r01/zones.json; do git -C "$REPO" show "$S:docs/design/$f" > "$OUT/$(basename "$f")"; done
