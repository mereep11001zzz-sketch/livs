#!/usr/bin/env bash
set -euo pipefail
repo="$1"; d="$2"; mkdir -p "$d"
rev=d5083a59b7c8cc122fec9aa89a24b0095597b6e6
get(){ git -C "$repo" show "$rev:docs/design/$1" > "$d/$2"; }
get world-elevation-r01/elevation-candidate.npz elevation-candidate.npz
get world-minashiro-r01/island-patch.npz island-patch.npz
get world-coastline-repair-r01/global/combined-land-topology.npz combined-land-topology.npz
get world-coastline-repair-r01/central/preferred-patch.npz central.npz
get world-coastline-repair-r01/east/east-C2-hybrid.npz east-C2-hybrid.npz
get world-coastline-repair-r01/arabia/preferred-patch.npz arabia.npz
get world-urban-supply-review-r01/global/hubs.json hubs.json
(
 cd "$d"
 sha256sum -c <<'SUM'
d913d8003a2491993a097bf7131c7914bba59c059687cb978cafbe974f6ca216  elevation-candidate.npz
aa4b2c3e8a6967e06139e740ae23f5d5af2e9193a887d7a5964f47d79f85dbd7  island-patch.npz
8a46b0603b899697ac1f4e48b83f0a6be92f6c3e0047a31768e124e769d957c1  combined-land-topology.npz
589aafd71ba04e3b5719bada1336e0f88cb3a16e1f7c92d7f7d1e78a871f1fde  central.npz
1e48b19c50a8b4db61f222f60bf79d2a0be29f266c8e91dc585296ba2a55eba2  east-C2-hybrid.npz
af65584d88c0a7cdfdcef799155e7265314da67da237d07411d64d6fb24d7f77  arabia.npz
0d1590bd2e3d829a8c9ea5d434146e3b32796e5a6af762d28028b3affbf12e3f  hubs.json
SUM
)
