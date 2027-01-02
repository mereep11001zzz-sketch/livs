#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp";mkdir -p w142-r20 build evidence
cp "$here/build/livs_w142_r21" build/livs_w142_r20
cp -a "$here/input" .
cp "$here/w142-r21/"{test.py,standard.txt,FX01-original.glb} w142-r20
cp "$here/"{verify*.py,prior_regression.sh,prior_r09_regression.sh,prior_r10_regression.sh,prior_r11_regression.sh,prior_r12_regression.sh,prior_r13_regression.sh,prior_r14_regression.sh,prior_r15_regression.sh,prior_r16_regression.sh,prior_r17_regression.sh,prior_r18_regression.sh,prior_r19_regression.sh,run15.sh,run16.sh,run17.sh,run18.sh,run19.sh,run20.sh} .
cp -a "$here/legacy-evidence" .
bash prior_r19_regression.sh
bash run20.sh
cp evidence/{w142-regression.json,r07-regression.json,r08-regression.json,r09-results.json,r10-results.json,r11-results.json,r12-results.json,r13-results.json,r14-results.json,r15-results.json,r16-results.json,r17-results.json,r18-results.json,r19-results.json,r20-results.json} "$here/evidence/"
