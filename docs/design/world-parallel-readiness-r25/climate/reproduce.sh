#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")";tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json REF-wave_{A,B,C}.json FINE-wave_{A,B,C}.json replay.sha256 "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LIVS_GEOM_CACHE="$tmp/pressure" LIVS_LOCAL_CACHE="$tmp/local"
for n in wave_B wave_C;do for l in 2 3 4;do for c in R24H R25T R25C R25P;do python assess_mean.py 1250000 "$n" "$l" 1 normal "$c";done;done;done
for c in normal no_coriolis no_relative_vorticity;do if [ "$c" = normal ];then n=2;else n=1;fi;python assess_mean.py 1250000 wave_B 3 "$n" "$c" R25C;done
for l in 2 3 4;do for c in R24H R25T R25C R25P;do python tendency_check.py "$l" "$c";done;for c in R25T R25C;do python krylov_operator_check.py "$l" "$c";python independent_modes.py "$l" "$c";done;done
for c in R25T R25C;do if grep -q "INDEPENDENT-MODES-5-$c.json" replay.sha256;then python independent_modes.py 5 "$c";fi;done
for c in normal no_coriolis no_relative_vorticity;do if [ "$c" = normal ];then n=2;else n=1;fi;python assess_mean.py 1250000 wave_B 3 "$n" "$c" R25P;done
for l in 2 3 4;do python krylov_operator_check.py "$l" R25P;python replacement_check.py "$l";done
for l in 2 3 4 5;do python independent_replacement.py "$l";done
if grep -q NUM-wave_B-5-1250000-R25P-1-normal.json replay.sha256;then python assess_mean.py 1250000 wave_B 5 1 normal R25P;fi
sha256sum -c replay.sha256
