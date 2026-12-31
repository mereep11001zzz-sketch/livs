#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python test_r05.py >test-r05.log 2>&1
for job in 'TEST15 15 1 4 warm 45 1 1' 'WARM15 15 30 4 warm 60 1 1' 'HALF15 15 30 8 warm 30 1 1' 'COLD15 15 30 4 cold 60 1 1' 'FINE30 30 30 4 warm 25 1 1' 'ANNUAL10 10 365 4 warm 100 1 1' 'ANNUAL_NOMIX10 10 365 4 warm 100 1 0'; do
 set -- $job
 python -u coupled.py "$@" > "$1.log" 2>&1 || echo "$1 failed; retained log"
done
python compare.py
python country_screen.py
python plot.py
python finalize.py
