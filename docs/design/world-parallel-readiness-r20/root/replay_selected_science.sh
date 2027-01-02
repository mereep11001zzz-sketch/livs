#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";ROOT="$(realpath "$P/..")";R="${2:-$P/readback/restored}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp/r20-remote-mpl
T="$(mktemp -d "$ROOT/r20-science-replay.XXXXXX")";trap 'rm -rf "$T"' EXIT
mkdir -p "$T/parallel-r20"
for i in $(seq -w 4 19); do ln -s "$ROOT/parallel-r$i" "$T/parallel-r$i";done
ln -s "$ROOT/oss-acquisition-r01" "$T/oss-acquisition-r01"
case "$1" in
 supply)
  mkdir -p "$T/parallel-r20/supply";cp "$R/supply/"*.py "$T/parallel-r20/supply/"
  cd "$T/parallel-r20/supply"
  export R20_OUTPUT="$T/output";python r20_model.py;python observations.py;python -c "import alias"
  for f in source-lock.json PARTITION-CANDIDATES.json PARTITION-AUDIT.tsv OBSERVATION-DETECTION.tsv NINE-ANCHOR-ALIAS.tsv;do cmp "$R/supply/$f" "$R20_OUTPUT/$f";echo "Recovered exact $f";done
  ;;
 body)
  mkdir -p "$T/parallel-r20/body";cp "$R/body/"*.py "$R/body/R20-wrong-edge-120.json" "$R/body/R20-inclined-120.json" "$R/body/R20-unload-120.json" "$R/body/R20-event-120.json" "$R/body/R20-balanced-120.json" "$T/parallel-r20/body/"
  cd "$T/parallel-r20/body";python replay.py;python replay_event.py
  for f in R20-REPLAY.json R20-REPLAY-EVENT.json;do cmp "$f" "$R/body/$f";echo "Recovered exact $f";done
  ;;
 climate)
  cp -a "$R/climate" "$T/parallel-r20/"
  cd "$T/parallel-r20/climate";bash reproduce-selected.sh
  ;;
 ai)
  mkdir -p "$T/parallel-r20/cpu-ai";ln -s "$R/contract" "$T/parallel-r20/contract";cp "$R/cpu-ai/"*.py "$R/cpu-ai/"*.cpp "$R/cpu-ai/"*.h "$R/cpu-ai/rebuild.sh" "$T/parallel-r20/cpu-ai/"
  cd "$T/parallel-r20/cpu-ai";bash rebuild.sh .
  for f in liblivs_route_r20.a liblivs_route_r20.so;do cmp "$f" "$R/cpu-ai/$f";echo "Recovered exact $f";done
  for s in verify_frontier_r20 verify_temporal_r20 verify_task_r20 verify_scheduler verify_clock verify_occurrence verify_binding verify_slot verify_coop;do python "$s.py" --lib "$(pwd)/liblivs_route_r20.so" --out "$(pwd)";done
  for n in TEST-RESULTS.json KNOWN-REGRESSION.json FRONTIER-CONTROLS.json TEMPORAL-TESTS.json TEMPORAL-CONTROLS.json TASK-TESTS.json TASK-CONTROLS.json SCHEDULER-TESTS.json CLOCK-TESTS.json OCCURRENCE-TESTS.json BINDING-TESTS.json SLOT-TESTS.json COOP-TESTS.json;do cmp "$n" "$R/cpu-ai/$n";echo "Recovered exact $n";done
  D="$R/contract"
  for id in A-coop A-coop-one A-coop-no-consent B-other; do
   python audit_coop.py --directory "$D/evidence/${id}20" --command "$D/input/${id}-r20.txt" --lib "$(pwd)/liblivs_route_r20.so" --out "NATIVE-$id.json" >/dev/null
   cmp "NATIVE-$id.json" "$R/cpu-ai/NATIVE-$id.json"; echo "Recovered exact NATIVE-$id.json"
  done
  for id in A-handoff A-handoff-nodrive A-auto-cross A-cross-control; do
   python audit_exclusive.py --directory "$D/evidence/${id}20" --command "$D/input/${id}-r20.txt" --manifest "$D/input/A-alt78-fixture.tsv" --lib "$(pwd)/liblivs_route_r20.so" --out "NATIVE-$id.json" >/dev/null
   cmp "NATIVE-$id.json" "$R/cpu-ai/NATIVE-$id.json"; echo "Recovered exact NATIVE-$id.json"
  done
  python audit_cross.py --directory "$D/evidence/A-auto-cross20" --manifest "$D/input/A-alt78-fixture.tsv" --out NATIVE-cross-sweep.json >/dev/null
  cmp NATIVE-cross-sweep.json "$R/cpu-ai/NATIVE-cross-sweep.json";echo "Recovered exact NATIVE-cross-sweep.json"
  ;;
 *) exit 1;;
esac
