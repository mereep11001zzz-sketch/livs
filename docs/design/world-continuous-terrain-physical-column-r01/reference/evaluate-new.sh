#!/bin/bash
set -euo pipefail
d=/tmp/livs-w116-reference
for q in F P PF; do
 h=/tmp/livs-w116-terrain-work/F.bin
 [ "$q" = P ] && h=/tmp/livs-w111-terrain-work/D-height_m.bin
 # Raw W110 fixed thresholds: P/PF physical calendar absolute rainfall counts only TRACE, never acceptance.
 python /tmp/livs-w113-regions/verify.py --frozen /tmp/livs-w110-regions --broad-source /tmp/livs-w110-shared --baseline /tmp/livs-w110-mixing/baseline-replay --D-height "$h" --out "$d"/fixed-"$q" "$q":D:/tmp/livs-w116-climate/"$q"
done
python /tmp/livs-w113-regions/layer-verify.py --out "$d"/F-layer-verification.json F:/tmp/livs-w116-climate/F
python "$d"/physical-qa.py --out "$d"/physical-verification.json P:/tmp/livs-w116-climate/P PF:/tmp/livs-w116-climate/PF
