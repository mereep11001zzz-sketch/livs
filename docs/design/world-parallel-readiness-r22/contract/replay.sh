#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cp -r "$here/"{input,third-party,legacy-evidence,verify*.py,prior*.sh,build22.sh,run15.sh,run16.sh,run17.sh,run18.sh,run19.sh,run20.sh,run21.sh,run22.sh} .
mkdir -p w142-r22 build evidence
cp -r "$here/w142-r22/"{src,prior,CMakeLists.txt,README.md,FX01-original.glb,test.py,standard.txt} w142-r22
bash build22.sh
bash prior_r21_regression.sh
bash run22.sh
sha256sum -c "$here/replay-evidence.sha256"
