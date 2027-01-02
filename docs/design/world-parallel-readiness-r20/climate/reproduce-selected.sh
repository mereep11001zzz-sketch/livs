#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")";tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json replay-verified.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LIVS_GEOM_CACHE="$tmp/cache"
for n in wave_B wave_C;do for l in 2 3;do for c in R19Q R20Q R20B R20M R20T;do python assess_mean.py 1250000 "$n" "$l" 1 normal "$c";done;done;done
python pressure_cache_check.py 2
python estimator_check.py 2
python toroidal_estimator_check.py 2
sha256sum -c replay-verified.sha256
