#!/usr/bin/env bash
set -euo pipefail
repo="$1"; d="$2"; mkdir -p "$d"
rev=b8e14822756b457138763010ce74fa1a8dc249ab
git -C "$repo" show "$rev:docs/design/world-elevation-r01/elevation-candidate.npz" > "$d/elevation-candidate.npz"
git -C "$repo" show "$rev:docs/design/world-minashiro-r01/island-patch.npz" > "$d/island-patch.npz"
git -C "$repo" show "$rev:docs/design/world-coastline-repair-r01/global/combined-land-topology.npz" > "$d/combined-land-topology.npz"
git -C "$repo" show "$rev:docs/design/world-restored-region-comparison-r01/terrain/terrain-C-patch.npz" > "$d/terrain-C-patch.npz"
git -C "$repo" show "$rev:docs/design/world-integrated-natural-r01/terrain/L-from-C-height-patch.npz" > "$d/L-from-C-height-patch.npz"
git -C "$repo" show "$rev:docs/design/world-177-natural-review-r01/ledger/territorial-allocation-candidate.npz" > "$d/territorial-allocation-W108.npz"
git -C "$repo" show "$rev:docs/design/world-integrated-natural-r01/climate/L-review.json" > "$d/L-review.json"
git -C "$repo" show "$rev:docs/design/world-urban-supply-review-r01/global/hubs.json" > "$d/hubs.json"
git -C "$repo" show "$rev:docs/design/world-climate-cause-controls-r01/orography/transect-geometry.json" > "$d/transect-geometry.json"
(cd "$d"; sha256sum -c <<'SUM'
d913d8003a2491993a097bf7131c7914bba59c059687cb978cafbe974f6ca216  elevation-candidate.npz
aa4b2c3e8a6967e06139e740ae23f5d5af2e9193a887d7a5964f47d79f85dbd7  island-patch.npz
8a46b0603b899697ac1f4e48b83f0a6be92f6c3e0047a31768e124e769d957c1  combined-land-topology.npz
33e35f29566617e1c72c52fe651e5d97ae5142a6907aae771477ede96371257b  terrain-C-patch.npz
e1505c78f8ddc7c87516798ef6b3975a48a5ef5dd72c3b0b64393ca5cd20065c  L-from-C-height-patch.npz
0d1590bd2e3d829a8c9ea5d434146e3b32796e5a6af762d28028b3affbf12e3f  hubs.json
da9d0cb347ba0676a2ee7834eb56a2e022589270a17f132247e3318757ee4e76  transect-geometry.json
78fe31a31de0c0e07c2c6e94f3bf26031cff090e6c1f3c80336e490c6b194a65  territorial-allocation-W108.npz
4dd7c5d0c85b0a20b85fb8e526202812b350e9b9b14c50516a66f6c4f7d17a6f  L-review.json
SUM
)
