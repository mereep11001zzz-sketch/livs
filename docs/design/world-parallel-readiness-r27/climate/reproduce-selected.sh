#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")";tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json selected.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LIVS_GEOM_CACHE="$tmp/pressure" LIVS_LOCAL_CACHE="$tmp/local"
for n in wave_B wave_C;do for l in 2 3;do for c in R26P R27R;do python assess_mean.py 1250000 "$n" "$l" 1 normal "$c";done;done;done
python tendency_check.py 2 R27R
python krylov_operator_check.py 2 R27R
python scale_benchmark.py 3
python batched_projection.py 3
python active_transport.py 5
python active_transport_hybrid.py 5
python multirate_transport.py 5
sha256sum -c selected.sha256
