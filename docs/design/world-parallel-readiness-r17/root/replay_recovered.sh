#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";ROOT="$(realpath "$P/..")";R="$P/readback/restored";T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
mkdir -p "$T/cpu-physics/results" "$T/root"
cp "$R/cpu-physics"/{physics_bridge.cpp,physics_bridge.h,build.sh,schedule_probe.cpp,profiles.tsv,verify_control.py,verify_native_profiles.py} "$T/cpu-physics/"
cp "$R/root"/{civil_oracle.py,clock_oracle.py,native_profiles.py,cross_verify.py} "$T/root/"
ln -s "$R/contract" "$T/contract"
OSS_ROOT="$ROOT/oss-acquisition-r01" bash "$T/cpu-physics/build.sh"
"$T/cpu-physics/build/schedule_probe" "$T/cpu-physics/profiles.tsv" "$T/cpu-physics/results/pose.csv" > "$T/cpu-physics/results/probe.log"
python "$T/cpu-physics/verify_control.py"
python "$T/root/native_profiles.py"
"$T/cpu-physics/build/schedule_probe" "$T/cpu-physics/native-profiles.tsv" "$T/cpu-physics/results/native-pose.csv" > "$T/cpu-physics/results/native-probe.log"
python "$T/cpu-physics/verify_native_profiles.py" "$T/cpu-physics/results" "$T/cpu-physics/native-profiles.tsv"
python "$T/root/clock_oracle.py"
python "$T/root/cross_verify.py"
for n in cpu-physics/build/liblivs_physics_bridge.a cpu-physics/results/pose.csv cpu-physics/results/CONTROL-RESULT.json cpu-physics/native-profiles.tsv cpu-physics/results/native-pose.csv cpu-physics/results/NATIVE-PROFILES-RESULT.json root/NATIVE-INPUT-CASES.json root/CLOCK-ORACLE.json root/CIVIL-ORACLE.json root/CROSS-VERIFY.json; do cmp "$T/$n" "$R/$n"; echo "Recovered exact $n"; done
