#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";ROOT="$(realpath "$P/..")";R="${2:-$P/readback/restored}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp/r19-remote-mpl
T="$(mktemp -d "$ROOT/r19-science-replay.XXXXXX")";trap 'rm -rf "$T"' EXIT
mkdir -p "$T/parallel-r19"
for i in $(seq -w 4 18); do ln -s "$ROOT/parallel-r$i" "$T/parallel-r$i";done
ln -s "$ROOT/oss-acquisition-r01" "$T/oss-acquisition-r01"
case "$1" in
 supply)
  mkdir -p "$T/parallel-r19/supply";cp "$R/supply/"*.py "$T/parallel-r19/supply/"
  cd "$T/parallel-r19/supply"
  export R19_OUTPUT="$T/output";python face_model.py;python uncertainty.py
  for f in source-lock.json PHYSICAL-FACE-REGISTRY.tsv SYNTHETIC-FACE-OBSERVATIONS.tsv FACE-FLOW-BOUNDS.tsv SAME-ANCHOR-FACE-NEGATIVE.tsv SYNTHETIC-NOISY-FACE-BOUNDS.tsv FALSE-EXACT-FACE-NEGATIVE.tsv;do cmp "$R/supply/$f" "$R19_OUTPUT/$f";echo "Recovered exact $f";done
  ;;
 body)
  mkdir -p "$T/parallel-r19/body";cp "$R/body/"*.py "$R/body/R19-selected-120.json" "$R/body/R19-tilted-negative-120.json" "$R/body/R19-gentle-120.json" "$T/parallel-r19/body/"
  cd "$T/parallel-r19/body";python replay.py;python replay_gentle.py
  for f in R19-REPLAY.json R19-REPLAY-GENTLE.json;do cmp "$f" "$R/body/$f";echo "Recovered exact $f";done
  ;;
 climate)
  cp -a "$R/climate" "$T/parallel-r19/"
  cd "$T/parallel-r19/climate";bash reproduce-selected.sh
  ;;
 ai)
  mkdir -p "$T/parallel-r19/cpu-ai";ln -s "$R/contract" "$T/parallel-r19/contract";cp "$R/cpu-ai/"*.py "$R/cpu-ai/"*.cpp "$R/cpu-ai/"*.h "$R/cpu-ai/rebuild.sh" "$T/parallel-r19/cpu-ai/"
  cd "$T/parallel-r19/cpu-ai";bash rebuild.sh .
  for f in liblivs_route_r19.a liblivs_route_r19.so;do cmp "$f" "$R/cpu-ai/$f";echo "Recovered exact $f";done
  for s in verify_frontier_r19 verify_temporal_r19 verify_task_r19 verify_scheduler verify_clock verify_occurrence verify_binding verify_slot;do python "$s.py" --lib "$(pwd)/liblivs_route_r19.so" --out "$(pwd)";done
  for n in TEST-RESULTS.json KNOWN-REGRESSION.json FRONTIER-CONTROLS.json TEMPORAL-TESTS.json TEMPORAL-CONTROLS.json TASK-TESTS.json TASK-CONTROLS.json SCHEDULER-TESTS.json CLOCK-TESTS.json OCCURRENCE-TESTS.json BINDING-TESTS.json SLOT-TESTS.json;do cmp "$n" "$R/cpu-ai/$n";echo "Recovered exact $n";done
  D="$R/contract"
  for kv in "main A-main19 A-main A-alt78" "contention A-contention19 A-contention A-alt78" "important A-important19 A-important A-alt78" "cross A-cross19 A-cross A-alt78" "cross-uncontrolled A-cross-uncontrolled19 A-cross-uncontrolled A-alt78" "B-other B-other19 B-other B-full-test-room";do
   read -r n case input layout <<<"$kv"
   python audit_native.py --directory "$D/evidence/$case" --manifest "$D/input/$layout-fixture.tsv" --command "$D/input/$input-r19.txt" --lib "$(pwd)/liblivs_route_r19.so" --out "NATIVE-$n.json" >/dev/null
   cmp "NATIVE-$n.json" "$R/cpu-ai/NATIVE-$n.json";echo "Recovered exact NATIVE-$n.json"
  done
  ;;
 *) exit 1;;
esac
