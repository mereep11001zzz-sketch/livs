#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp";mkdir -p w142-r25 build evidence
cp "$here/build/livs_w142_r26" build/livs_w142_r25
cp -a "$here/input" .
cp "$here/w142-r26/"{test.py,standard.txt,FX01-original.glb} w142-r25
cp "$here/"{verify*.py,prior_regression.sh,prior_r09_regression.sh,prior_r10_regression.sh,prior_r11_regression.sh,prior_r12_regression.sh,prior_r13_regression.sh,prior_r14_regression.sh,prior_r15_regression.sh,prior_r16_regression.sh,prior_r17_regression.sh,prior_r18_regression.sh,prior_r19_regression.sh,prior_r20_regression.sh,prior_r21_regression.sh,prior_r22_regression.sh,prior_r23_regression.sh,prior_r24_regression.sh,run15.sh,run16.sh,run17.sh,run18.sh,run19.sh,run20.sh,run21.sh,run22.sh,run23.sh,run24.sh,run25.sh} .
cp -a "$here/legacy-evidence" .
bash prior_r24_regression.sh
bash run25.sh
cp evidence/{w142-regression.json,r07-regression.json,r08-regression.json,r09-results.json,r10-results.json,r11-results.json,r12-results.json,r13-results.json,r14-results.json,r15-results.json,r16-results.json,r17-results.json,r18-results.json,r19-results.json,r20-results.json,r21-results.json,r22-results.json,r23-results.json,r24-results.json,r25-results.json} "$here/evidence/"
