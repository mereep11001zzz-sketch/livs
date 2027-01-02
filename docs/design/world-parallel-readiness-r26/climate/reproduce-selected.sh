#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")";tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json selected.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LIVS_GEOM_CACHE="$tmp/pressure" LIVS_LOCAL_CACHE="$tmp/local"
for n in wave_B wave_C;do for l in 2 3;do python assess_mean.py 1250000 "$n" "$l" 1 normal R26P;done;done
python tendency_check.py 2 R26P
python krylov_operator_check.py 2 R26P
python replacement_check.py 2
python independent_replacement.py 2
python refinement_probe.py
sha256sum -c selected.sha256
