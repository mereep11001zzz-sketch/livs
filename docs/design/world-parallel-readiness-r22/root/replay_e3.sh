#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";R="${1:-$P/readback/restored}"
bash "$R/cpu-physics/replay.sh"
T="$(mktemp -d)";trap 'rm -rf "$T"' EXIT
mkdir "$T/root";cp "$R/root/"{cross_approach.py,civil_oracle.py} "$T/root/"
ln -s "$R/cpu-physics" "$T/cpu-physics";ln -s "$R/contract" "$T/contract"
python "$T/root/cross_approach.py";python "$T/root/civil_oracle.py"
for f in CROSS-APPROACH.json CIVIL-ORACLE.json;do cmp "$T/root/$f" "$R/root/$f";sha256sum "$T/root/$f";done
