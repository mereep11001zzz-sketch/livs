#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cp -r "$here/"{input,third-party,legacy-evidence,verify*.py,prior*.sh,build25.sh,run15.sh,run16.sh,run17.sh,run18.sh,run19.sh,run20.sh,run21.sh,run22.sh,run23.sh,run24.sh,run25.sh} .
mkdir -p w142-r25 build evidence
cp -r "$here/w142-r25/"{src,prior,CMakeLists.txt,README.md,FX01-original.glb,test.py,standard.txt} w142-r25
bash build25.sh
bash prior_r24_regression.sh
bash run25.sh
sha256sum -c "$here/replay-evidence.sha256"
