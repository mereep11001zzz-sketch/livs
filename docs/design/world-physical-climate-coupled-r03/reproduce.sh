#!/bin/bash
set -euo pipefail
# Run from the R03 folder in the repository. Use separate work directory and original geography.
here="$(cd "$(dirname "$0")" && pwd)"
w="${1:-$(mktemp -d)}"
mkdir -p "$w/livs-physical-climate-r03" "$w/livs-minashiro-south-r02"
cp "$here"/{coupled,transport,test_transport,total_energy_fixture,stress_exchange_fixture,ocean_wave_fixture,ocean_wind_fixture,staggered_ocean_fixture,compare,country_screen,report,plot,plot_annual}.py "$w/livs-physical-climate-r03/"
cp "$here/../world-design-recovery-2027-01-01/workspace/livs-minashiro-south-r02/N08-geography-design-r02.npz" "$w/livs-minashiro-south-r02/"
echo "8820467565c5ff6b7e9d32d67901dbc3a8904f78d11371dd0fc1f42b3b3305d3  $w/livs-minashiro-south-r02/N08-geography-design-r02.npz" | sha256sum -c -
cp "$here/../world-design-recovery-2027-01-01/workspace/livs-minashiro-south-r02/"{island-drainage-design.tsv,monthly-climate-design.tsv} "$w/livs-minashiro-south-r02/"
mkdir -p "$w/livs-history-society-r05"
cp "$here/../world-design-recovery-2027-01-01/workspace/livs-history-society-r05/geo-177-crosswalk.tsv" "$w/livs-history-society-r05/"
cd "$w/livs-physical-climate-r03"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python test_transport.py > fixture.log 2>&1
python total_energy_fixture.py > total-energy-fixture.log 2>&1
python stress_exchange_fixture.py > stress-exchange-fixture.log 2>&1
python ocean_wave_fixture.py > ocean-wave-fixture.log 2>&1
python ocean_wind_fixture.py > ocean-wind-fixture.log 2>&1
python staggered_ocean_fixture.py > staggered-ocean-fixture.log 2>&1
for spec in 'TEST15 15 1 4 warm 60 1' 'WARM15 15 30 4 warm 60 1' 'HALF15 15 30 8 warm 30 1' 'COLD15 15 30 4 cold 60 1' 'OFF15 15 30 4 warm 60 0' 'FINE30 30 30 4 warm 25 1' 'ANNUAL10 10 365 4 warm 100 1' 'ANNUAL_OFF10 10 365 4 warm 100 0'; do
 set -- $spec
 python coupled.py $spec > "$1.log" 2>&1 || echo "FAILED: $spec; see log"
done
python compare.py > comparison.log 2>&1
python country_screen.py
python report.py
MPLCONFIGDIR="$w/mpl" python plot.py > plot.log 2>&1
MPLCONFIGDIR="$w/mpl" python plot_annual.py > plot-annual.log 2>&1
echo "outputs: $w/livs-physical-climate-r03"
