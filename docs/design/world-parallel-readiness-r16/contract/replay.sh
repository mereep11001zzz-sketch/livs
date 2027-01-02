#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
cp -r "$here/"{input,third-party,legacy-evidence,verify*.py,prior*.sh,build16.sh,run15.sh,run16.sh} .
mkdir -p w142-r16 build evidence
cp -r "$here/w142-r16/"{src,prior,CMakeLists.txt,README.md,FX01-original.glb,test.py,standard.txt} w142-r16
bash build16.sh
bash prior_r15_regression.sh
bash run16.sh
sha256sum -c "$here/replay-evidence.sha256"
