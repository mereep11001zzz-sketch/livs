#!/usr/bin/env bash
set -euo pipefail
# Arguments: W109 geometry input directory, W109 archival L climate dir, W58 reference NPZ, W109 current ocean ledger, parameterized runner, local result directory.
src="$1"; base="$2"; old="$3"; ocean="$4"; runner="$5"; work="$6"; results="$7"
mkdir -p "$work/zero" "$results"
# This is only one changed coefficient (global), no terrain/mask/temperature/wind/diffusion/monsoon changes.
W110_ORO_SCALE=0 W110_DIFFUSION=.035 W110_MONSOON_SCALE=1 W110_OCEAN_EVAP_SCALE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python "$runner" W58 "$src" "$work/zero" "$ocean" "$old" "$src/L-from-C-height-patch.npz"
python "$(dirname "$0")/geometry.py" "$src" "$results"
python "$(dirname "$0")/compare.py" "$src" "$base" "$work/zero" "$results" "$runner" "$ocean"
python "$(dirname "$0")/draw-geography.py" "$src" "$results"
