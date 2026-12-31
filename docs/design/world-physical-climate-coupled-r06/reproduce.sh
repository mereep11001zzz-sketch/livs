#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python test_r06.py >test-r06.log 2>&1
KLOW=$(python -c 'print(160000*(1250/6371)**2)')
for job in "TEST15 15 1 4 warm 45 1 1 160000 band" "WARM15 15 30 4 warm 60 1 1 160000 band" "HALF15 15 30 8 warm 30 1 1 160000 band" "COLD15 15 30 4 cold 60 1 1 160000 band" "FINE30 30 30 4 warm 25 1 1 160000 band" "ANNUAL10 10 365 4 warm 100 1 1 160000 band" "ANNUAL_GREY10 10 365 4 warm 100 1 1 160000 grey" "ANNUAL_SMALLK10 10 365 4 warm 100 1 1 $KLOW band"; do
 set -- $job
 python -u coupled.py "$@" > "$1.log" 2>&1 || echo "$1 failed; retained log"
done
python compare.py;python country_screen.py;python diagnose_annual.py;python plot.py;python finalize.py
python diffusion_contrast.py
for job in "BUDGET_HIGH10 10 30 4 warm 100 1 1 160000 band" "BUDGET_SMALL10 10 30 4 warm 100 1 1 $KLOW band" "BUDGET_GREY10 10 30 4 warm 100 1 1 160000 grey"; do
 set -- $job
 python -u budget_probe.py "$@" > "$1.log" 2>&1
done
python budget_diagnostics.py
python finalize_extra.py
