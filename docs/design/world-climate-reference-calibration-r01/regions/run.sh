#!/bin/bash
set -euo pipefail
d=/tmp/livs-w113-regions
# Exact W111 D and W112 G control, no new sim
cases=(D:D:/tmp/livs-w111-climate/D G:D:/tmp/livs-w112-climate/G U:D:/tmp/livs-w113-climate/U X:D:/tmp/livs-w113-climate/X C:D:/tmp/livs-w113-climate/C)
python "$d"/verify.py --frozen /tmp/livs-w110-regions --broad-source /tmp/livs-w110-shared --baseline /tmp/livs-w110-mixing/baseline-replay --D-height /tmp/livs-w111-terrain-work/D-height_m.bin --out "$d" "${cases[@]}"
python "$d"/secondary.py --groups /tmp/livs-w110-regions/groups.json --source /tmp/livs-w110-shared --D-height /tmp/livs-w111-terrain-work/D-height_m.bin --transects /tmp/livs-w111-terrain/terrain-review.json --out "$d"/secondary-diagnostic.json "${cases[@]}"
python "$d"/layer-verify.py --out "$d"/layer-verification.json G:/tmp/livs-w112-climate/G U:/tmp/livs-w113-climate/U X:/tmp/livs-w113-climate/X C:/tmp/livs-w113-climate/C
python "$d"/cause-compare.py --dir "$d"
python "$d"/factor-verify.py --base /tmp/livs-w112-climate/G --out "$d"/factor-verification.json U:/tmp/livs-w113-climate/U X:/tmp/livs-w113-climate/X C:/tmp/livs-w113-climate/C
python "$d"/reference-shape.py --reference /tmp/livs-w113-reference-surface/seasonal-reference.json --dir "$d"
