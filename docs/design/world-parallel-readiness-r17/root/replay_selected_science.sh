#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)";ROOT="$(realpath "$P/..")";R="$P/readback/restored"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLCONFIGDIR=/tmp/r17-remote-mpl
case "$1" in
 climate)
  T="$(mktemp -d)";trap 'rm -rf "$T"' EXIT
  cp "$R/climate/"{*.py,PLAN.json,DYNAMIC-GATES.json,GATES-FROZEN.json,REF-wave_{A,B,C}.json,FINE-wave_{A,B,C}.json,replay-verified.sha256} "$T/"
  cd "$T"
  for n in wave_B wave_C; do
   for l in 2 3 4; do python assess_mean.py 1250000 "$n" "$l" 1 normal R17D; done
   python assess_mean.py 1250000 "$n" 2 1 normal R17Q
  done
  python tendency_check.py 2 R17Q
  python bench_order.py 2
  python bench_order.py 3
  python cache_check.py
  sha256sum -c replay-verified.sha256
  ;;
 supply)
  T="$(mktemp -d "$ROOT/r17-supply-replay.XXXXXX")";trap 'rm -rf "$T"' EXIT
  mkdir -p "$T/parallel-r17/supply";ln -s "$ROOT/parallel-r16" "$T/parallel-r16"
  cp "$R/supply/"*.* "$T/parallel-r17/supply/"
  bash "$T/parallel-r17/supply/replay.sh"
  cmp "$T/parallel-r17/supply/REPLAY-CHECK.json" "$R/supply/REPLAY-CHECK.json"
  ;;
 body)
  T="$(mktemp -d "$ROOT/r17-body-replay.XXXXXX")";trap 'rm -rf "$T"' EXIT
  for i in $(seq -w 4 16);do
   d=representative;[ "$i" -ge 13 ] && d=body
   mkdir -p "$T/parallel-r$i/readback/restored"
   cp -al "$ROOT/parallel-r$i/$d" "$T/parallel-r$i/"
   cp -al "$ROOT/parallel-r$i/readback/restored/$d" "$T/parallel-r$i/readback/restored/"
   cp "$ROOT/parallel-r$i/PUBLICATION-MANIFEST.json" "$T/parallel-r$i/"
  done
  mkdir -p "$T/parallel-r17/body";cp "$R/body/"*.py "$R/body/"REPLAY-*-before.sha256 "$T/parallel-r17/body/"
  cd "$T/parallel-r17/body"
  python run.py 120 .25 optimized-fast old
  python run.py 120 .25 optimized-fast new
  python run.py 120 .25 uniform old
  sha256sum -c REPLAY-selected-before.sha256
  sha256sum -c REPLAY-negative-before.sha256
  ;;
 *)exit 1;;
esac
