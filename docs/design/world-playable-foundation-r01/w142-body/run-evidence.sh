#!/bin/sh
set -eu
export OPENBLAS_NUM_THREADS=1
while [ ! -s E-results.json ]; do sleep 2; done
python render.py
python sections.py
blender -b --python bvh.py >bvh.log 2>&1
python verify.py >verify.log 2>&1
