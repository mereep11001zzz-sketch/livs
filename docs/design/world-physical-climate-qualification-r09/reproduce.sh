#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python fetch_reference.py
bash build_wrf.sh
python test_parcel.py >parcel.log
python test_rain.py >rain.log
python run_wrf.py >wrf.log
python sedimentation_test.py >sedimentation.log
python test_tvd_rain.py >tvd-rain.log
python profile_plume.py >profile.log
PYTHONPATH=deps python cloud_optics.py >cloud-optics.log
PYTHONPATH=deps python cloud_column_optics.py >cloud-column-optics.log
python ice_equilibrium.py >ice.log
python compare_results.py >comparison.log
python audit.py >audit.log
MPLCONFIGDIR="$PWD/.mpl" python figures.py >figure.log 2>&1
