#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp";mkdir -p w142-r15 build evidence
cp "$here/build/livs_w142_r16" build/livs_w142_r15
cp -a "$here/input" .
cp "$here/w142-r16/"{test.py,standard.txt,FX01-original.glb} w142-r15
cp "$here/"{verify*.py,prior_regression.sh,prior_r09_regression.sh,prior_r10_regression.sh,prior_r11_regression.sh,prior_r12_regression.sh,prior_r13_regression.sh,prior_r14_regression.sh,run15.sh} .
cp -a "$here/legacy-evidence" .
bash prior_r14_regression.sh
bash run15.sh
cp evidence/{w142-regression.json,r07-regression.json,r08-regression.json,r09-results.json,r10-results.json,r11-results.json,r12-results.json,r13-results.json,r14-results.json,r15-results.json} "$here/evidence/"
