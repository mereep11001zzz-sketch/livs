#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")";tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json selected.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LIVS_GEOM_CACHE="$tmp/pressure" LIVS_LOCAL_CACHE="$tmp/local"
for n in wave_B wave_C;do for l in 2 3;do for c in R24H R25T R25C R25P;do python assess_mean.py 1250000 "$n" "$l" 1 normal "$c";done;done;done
for c in R25T R25C;do python tendency_check.py 2 "$c";python krylov_operator_check.py 2 "$c";python independent_modes.py 2 "$c";done
python tendency_check.py 2 R25P
python krylov_operator_check.py 2 R25P
python independent_replacement.py 2
python replacement_check.py 2
sha256sum -c selected.sha256
