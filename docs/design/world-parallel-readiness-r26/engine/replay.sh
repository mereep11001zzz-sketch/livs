#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cp -r "$here/"{input,third-party,legacy-evidence,verify*.py,prior*.sh,build26.sh,run15.sh,run16.sh,run17.sh,run18.sh,run19.sh,run20.sh,run21.sh,run22.sh,run23.sh,run24.sh,run25.sh,run26.sh} .
mkdir -p w142-r26 build evidence
cp -r "$here/w142-r26/"{src,prior,CMakeLists.txt,README.md,FX01-original.glb,test.py,standard.txt} w142-r26
bash build26.sh
bash prior_r25_regression.sh
bash run26.sh
sha256sum -c "$here/replay-evidence.sha256"
