#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")";tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json replay-verified.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for n in wave_B wave_C;do for l in 2 3;do for c in R19H R19A R19B R19Q;do python assess_mean.py 1250000 "$n" "$l" 1 normal "$c";done;done;done
python product_operator_check.py 2 R19B
python reference_flux_check.py 2
python quadrature_reference_check.py 2
python matched_rhs_cost.py 2
sha256sum -c replay-verified.sha256
