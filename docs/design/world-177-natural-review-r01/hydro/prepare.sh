#!/usr/bin/env bash
set -euo pipefail
repo="$1"; d="$2"; mkdir -p "$d"
rev=cf3abd30e421bc55b65c8f9bdc6d8bc75b6976e3
git -C "$repo" show "$rev:docs/design/world-elevation-r01/elevation-candidate.npz" > "$d/elevation-candidate.npz"
git -C "$repo" show "$rev:docs/design/world-minashiro-r01/island-patch.npz" > "$d/island-patch.npz"
git -C "$repo" show "$rev:docs/design/world-coastline-repair-r01/global/combined-land-topology.npz" > "$d/combined-land-topology.npz"
git -C "$repo" show "$rev:docs/design/world-restored-region-comparison-r01/terrain/terrain-C-patch.npz" > "$d/world-restored-region-comparison-r01_terrain_terrain-C-patch.npz"
git -C "$repo" show "$rev:docs/design/world-water-terrain-r01/elevation-candidate.npz" > "$d/world-water-terrain-r01_elevation-candidate.npz"
git -C "$repo" show "$rev:docs/design/world-coastline-repair-r01/central/preferred-patch.npz" > "$d/central.npz"
git -C "$repo" show "$rev:docs/design/world-coastline-repair-r01/east/east-C2-hybrid.npz" > "$d/east-C2-hybrid.npz"
git -C "$repo" show "$rev:docs/design/world-coastline-repair-r01/arabia/preferred-patch.npz" > "$d/arabia.npz"
git -C "$repo" show "$rev:docs/design/world-urban-supply-review-r01/global/hubs.json" > "$d/hubs.json"
git -C "$repo" show "$rev:docs/design/world-coastline-repair-r01/ledger/final/territorial-allocation-candidate.npz" > "$d/territorial-allocation-candidate.npz"
git -C "$repo" show "$rev:docs/design/world-restored-region-comparison-r01/countries/recommended-country-candidates.json" > "$d/recommended-country-candidates.json"
(cd "$d"; sha256sum -c <<'SUM'
d913d8003a2491993a097bf7131c7914bba59c059687cb978cafbe974f6ca216  elevation-candidate.npz
aa4b2c3e8a6967e06139e740ae23f5d5af2e9193a887d7a5964f47d79f85dbd7  island-patch.npz
8a46b0603b899697ac1f4e48b83f0a6be92f6c3e0047a31768e124e769d957c1  combined-land-topology.npz
33e35f29566617e1c72c52fe651e5d97ae5142a6907aae771477ede96371257b  world-restored-region-comparison-r01_terrain_terrain-C-patch.npz
5c5eb8c60fe57695d0b08b7633b2fd9b45461f263fc09723985d72538438363c  world-water-terrain-r01_elevation-candidate.npz
589aafd71ba04e3b5719bada1336e0f88cb3a16e1f7c92d7f7d1e78a871f1fde  central.npz
1e48b19c50a8b4db61f222f60bf79d2a0be29f266c8e91dc585296ba2a55eba2  east-C2-hybrid.npz
af65584d88c0a7cdfdcef799155e7265314da67da237d07411d64d6fb24d7f77  arabia.npz
0d1590bd2e3d829a8c9ea5d434146e3b32796e5a6af762d28028b3affbf12e3f  hubs.json
7b9df712d46b3011a01306b5b686c1f2bfabd318afa4ff07875cea9253ca25bb  territorial-allocation-candidate.npz
8cb8ce385ff0bc54e39d12a26c69bea92fecd641b6e10ce2dcf59a7a4925125c  recommended-country-candidates.json
SUM
)
