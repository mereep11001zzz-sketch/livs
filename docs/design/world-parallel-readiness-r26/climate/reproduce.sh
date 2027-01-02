#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")";tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json replay.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LIVS_GEOM_CACHE="$tmp/pressure" LIVS_LOCAL_CACHE="$tmp/local"
for n in wave_B wave_C;do for l in 2 3 4;do python assess_mean.py 1250000 "$n" "$l" 1 normal R26P;done;done
for c in normal no_coriolis no_relative_vorticity;do if [ "$c" = normal ];then n=2;else n=1;fi;python assess_mean.py 1250000 wave_B 3 "$n" "$c" R26P;done
for l in 2 3 4;do python tendency_check.py "$l" R26P;python krylov_operator_check.py "$l" R26P;python replacement_check.py "$l";python independent_replacement.py "$l";done
if grep -q INDEPENDENT-MODES-5-R26P.json replay.sha256;then python independent_replacement.py 5;fi
if grep -q NUM-wave_C-5-1250000-R26P-1-normal.json replay.sha256;then python assess_mean.py 1250000 wave_C 5 1 normal R26P;fi
python refinement_probe.py
sha256sum -c replay.sha256
