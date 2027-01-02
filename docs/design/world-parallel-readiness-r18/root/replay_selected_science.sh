#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";ROOT="$(realpath "$P/..")";R="${2:-$P/readback/restored}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp/r18-remote-mpl
case "$1" in
 climate)
  (cd "$R/climate"; bash reproduce-selected.sh)
  ;;
 supply)
  T="$(mktemp -d "$ROOT/r18-supply-replay.XXXXXX")";trap 'rm -rf "$T"' EXIT
  mkdir -p "$T/parallel-r18/supply";ln -s "$ROOT/parallel-r17" "$T/parallel-r17"
  cp "$R/supply/"*.* "$T/parallel-r18/supply/"
  bash "$T/parallel-r18/supply/replay.sh"
  cmp "$T/parallel-r18/supply/REPLAY-CHECK.json" "$R/supply/REPLAY-CHECK.json"
  ;;
 body)
  T="$(mktemp -d "$ROOT/r18-body-replay.XXXXXX")";trap 'rm -rf "$T"' EXIT
  for i in $(seq -w 4 17);do
   d=representative;[ "$i" -ge 13 ] && d=body
   mkdir -p "$T/parallel-r$i/readback/restored"
   cp -al "$ROOT/parallel-r$i/$d" "$T/parallel-r$i/"
   cp -al "$ROOT/parallel-r$i/readback/restored/$d" "$T/parallel-r$i/readback/restored/"
   cp "$ROOT/parallel-r$i/PUBLICATION-MANIFEST.json" "$T/parallel-r$i/"
  done
  mkdir -p "$T/parallel-r18/body";cp "$R/body/"*.py "$R/body/REPLAY-before.sha256" "$T/parallel-r18/body/"
  cd "$T/parallel-r18/body"
  python run.py 120 strict
  python run.py 120 direct
  sha256sum -c REPLAY-before.sha256
  ;;
 ai)
  T="$(mktemp -d "$ROOT/r18-ai-replay.XXXXXX")";trap 'rm -rf "$T"' EXIT
  mkdir -p "$T/parallel-r18/cpu-ai";ln -s "$ROOT/parallel-r17" "$T/parallel-r17";ln -s "$R/contract" "$T/parallel-r18/contract"
  cp "$R/cpu-ai/"*.py "$R/cpu-ai/"*.cpp "$R/cpu-ai/"*.h "$R/cpu-ai/rebuild.sh" "$T/parallel-r18/cpu-ai/"
  cd "$T/parallel-r18/cpu-ai"
  bash rebuild.sh .
  cmp liblivs_route_r18.a "$R/cpu-ai/liblivs_route_r18.a"
  cmp liblivs_route_r18.so "$R/cpu-ai/liblivs_route_r18.so"
  for s in verify_frontier_r18 verify_temporal_r18 verify_task_r18 verify_scheduler verify_clock verify_occurrence verify_binding;do python "$s.py" --lib "$(pwd)/liblivs_route_r18.so" --out "$(pwd)"; done
  python reproduce_frozen_r17.py
  for n in TEST-RESULTS.json KNOWN-REGRESSION.json FRONTIER-CONTROLS.json TEMPORAL-TESTS.json TEMPORAL-CONTROLS.json TASK-TESTS.json TASK-CONTROLS.json SCHEDULER-TESTS.json CLOCK-TESTS.json OCCURRENCE-TESTS.json BINDING-TESTS.json FROZEN-R17-NO-BINDING.json;do cmp "$n" "$R/cpu-ai/$n";echo "Recovered E1 exact $n";done
  D="$R/contract"
  for kv in 'main A-main A-main-r18.txt' 'incidental A-incidental A-incidental-r18.txt' 'blocked-staging A-blocked-staging A-main-initial750-r18.txt'; do
   read -r n case input <<<"$kv"
   python audit_native.py --directory "$D/evidence/$case" --manifest "$D/input/A-alt78-fixture.tsv" --command "$D/input/$input" --lib "$(pwd)/liblivs_route_r18.so" --out "NATIVE-$n.json" >/dev/null
   cmp "NATIVE-$n.json" "$R/cpu-ai/NATIVE-$n.json";echo "Recovered native exact $n"
  done
  python audit_b.py >/dev/null
  python audit_matched.py >/dev/null
  for n in B-AUTH-NEGATIVE.json MATCHED-OBJECT-PROOF.json;do cmp "$n" "$R/cpu-ai/$n";echo "Recovered native exact $n"; done
  ;;
 *)exit 1;;
esac
