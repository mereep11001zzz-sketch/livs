#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python fetch_reference.py 
python test_hydrostatic.py >hydrostatic.log
python buoyancy.py >buoyancy.log
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for g in 256 128; do for n in 60 30 15 12 10 6 3; do rte-env/bin/python run_rte.py lw "$g" "$n" 3 >"lw$g-$n.log"; done; done
for g in 224 112; do for n in 60 30 15 6 5 4 3; do rte-env/bin/python run_rte.py sw "$g" "$n" 3 >"sw$g-$n.log"; done; done
rte-env/bin/python run_rte.py lw 256 60 1 -batch1 >lw256-60-batch1.log
rte-env/bin/python run_rte.py sw 224 60 1 -batch1 >sw224-60-batch1.log
rte-env/bin/python compare_rte.py >comparison.log
rte-env/bin/python pair_screen.py >pair-screen.log
rte-env/bin/python couple_column.py >coupling.log
rte-env/bin/python pack_flux.py pack
rte-env/bin/python audit.py >audit.log
MPLCONFIGDIR="$PWD/.mpl" python figures.py
