#!/usr/bin/env bash
# Reproduce full prerequisite W108 C/M and acquire W109 pinned evidence.
set -euo pipefail
repo="$1"; s="$2"; w="$3"; n="$4"
mkdir -p "$s" "$w" "$n" "$n/w108-builder" "$n/w108-replay"
rev=8b298edab8733e044cf81ce68df84f2ab5e67f0c
for f in prepare.sh rebuild.py route.cpp; do
 git -C "$repo" show "$rev:docs/design/world-177-natural-review-r01/hydro/$f" > "$n/w108-builder/$f"
done
bash "$n/w108-builder/prepare.sh" "$repo" "$s"
git -C "$repo" show "$rev:docs/design/world-177-natural-review-r01/hydro/review.json" > "$n/W108-review.json"
git -C "$repo" show "$rev:docs/design/world-water-terrain-r01/terrain-comparison.json" > "$n/W60-terrain-comparison.json"
python "$n/w108-builder/rebuild.py" "$s" "$n/w108-replay" "$w"
