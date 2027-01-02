#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")";tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json selected.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LIVS_GEOM_CACHE="$tmp/pressure" LIVS_LOCAL_CACHE="$tmp/local"
for l in 2 3;do python assess_mean.py 1250000 wave_B "$l" 1 normal R26P;done
for n in wave_B wave_C;do for l in 2 3;do for c in R28M R28S;do python assess_mean.py 1250000 "$n" "$l" 1 normal "$c";done;done;done
for c in R28M R28S;do python tendency_check.py 3 "$c";python krylov_operator_check.py 3 "$c";done
python fused_benchmark.py 3
python negative_projection.py 3
python mixed_projection.py 3
sha256sum -c selected.sha256
