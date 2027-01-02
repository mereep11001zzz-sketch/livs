#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cp -r "$here/"{input,third-party,legacy-evidence,verify*.py,prior*.sh,build17.sh,run15.sh,run16.sh,run17.sh} .
mkdir -p w142-r17 build evidence
cp -r "$here/w142-r17/"{src,prior,CMakeLists.txt,README.md,FX01-original.glb,test.py,standard.txt} w142-r17
bash build17.sh
bash prior_r16_regression.sh
bash run17.sh
sha256sum -c "$here/replay-evidence.sha256"
