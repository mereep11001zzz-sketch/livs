#!/bin/bash
set -euo pipefail
d=/tmp/livs-w115-reference
# W113 verification code has generic D-height argument; name E simply supplies actual E height to same locked W110 groups.
# The existing W110 group IDs remain intact, only height metadata is recalculated.
for q in H E EH; do
 h=/tmp/livs-w111-terrain-work/D-height_m.bin
 [ "$q" = H ] || h=/tmp/livs-w115-terrain-work/E-height_m.bin
 python /tmp/livs-w113-regions/verify.py --frozen /tmp/livs-w110-regions --broad-source /tmp/livs-w110-shared --baseline /tmp/livs-w110-mixing/baseline-replay --D-height "$h" --out "$d"/fixed-"$q" "$q":D:/tmp/livs-w115-climate/"$q"
done
python /tmp/livs-w113-regions/layer-verify.py --out "$d"/new-layer-verification.json H:/tmp/livs-w115-climate/H E:/tmp/livs-w115-climate/E EH:/tmp/livs-w115-climate/EH
