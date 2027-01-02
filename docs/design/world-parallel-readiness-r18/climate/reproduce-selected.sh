#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")";tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json replay-verified.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for n in wave_B wave_C;do for l in 2 3;do for c in R18U R18E R18L R18H;do python assess_mean.py 1250000 "$n" "$l" 1 normal "$c";done;done;done
for l in 2 3;do python pv_operator_check.py "$l";done
python flux_identity.py
python tendency_check.py 2 R18H
sha256sum -c replay-verified.sha256
