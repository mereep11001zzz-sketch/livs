#!/bin/bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
cp "$here/"{safety_bridge.cpp,safety_bridge.h,build.sh,explore.py,verify_safety.py,recontact.py} "$tmp/"
bash "$tmp/build.sh"
for f in safety_bridge.o liblivs_safety.a liblivs_safety.so;do cmp "$tmp/build/$f" "$here/build/$f";echo "Exact build $f";done
R26_OUTPUT="$tmp/results136" python "$tmp/verify_safety.py"
R26_RECONTACT_OUTPUT="$tmp/recontact-results" python "$tmp/recontact.py"
for d in results136 recontact-results;do for f in "$here/$d/"*;do cmp "$f" "$tmp/$d/$(basename "$f")";echo "Exact result $d/$(basename "$f")";done;done
# Initial 128-output version separately preserved and reproduced.
mkdir "$tmp/initial128";cp "$here/initial128/"{safety_bridge.cpp,safety_bridge.h,build.sh,explore.py,verify_safety.py} "$tmp/initial128/"
bash "$tmp/initial128/build.sh"
for f in safety_bridge.o liblivs_safety.a liblivs_safety.so;do cmp "$tmp/initial128/build/$f" "$here/initial128/build/$f";done
R26_OUTPUT="$tmp/initial128/results" python "$tmp/initial128/verify_safety.py"
for f in "$here/results/"*;do cmp "$f" "$tmp/initial128/results/$(basename "$f")";done
mkdir "$tmp/law-results"
cp "$here/probe_contact.cpp" "$here/audit_contact_law.py" "$tmp/"
g++ -std=c++17 -O2 -ffp-contract=off "$tmp/probe_contact.cpp" -o "$tmp/probe"
"$tmp/probe" > "$tmp/law-results/contact-probes.csv"
python "$tmp/audit_contact_law.py" "$tmp/law-results" > "$tmp/law-results/audit.log"
for f in contact-probes.csv CONTACT-LAW-AUDIT.json audit.log;do cmp "$tmp/law-results/$f" "$here/law-results/$f";echo "Exact contact law $f";done
