#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";R="${1:-$P/readback/restored}"
bash "$R/cpu-physics/replay.sh"
bash "$R/root/scale-research/replay.sh"
T="$(mktemp -d)";trap 'rm -rf "$T"' EXIT
mkdir "$T/root";cp "$R/root/"{cross_contact.py,civil_oracle.py,verify_transition.py} "$T/root/"
ln -s "$R/cpu-physics" "$T/cpu-physics";ln -s "$R/engine" "$T/engine"
python "$T/root/cross_contact.py";python "$T/root/civil_oracle.py";python "$T/root/verify_transition.py"
for f in CROSS-CONTACT.json CIVIL-ORACLE.json TRANSITION.json;do cmp "$T/root/$f" "$R/root/$f";sha256sum "$T/root/$f";done
