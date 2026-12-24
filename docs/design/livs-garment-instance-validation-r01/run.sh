#!/usr/bin/env bash
# Usage: bash run.sh verify|core|all /new/output/path
set -euo pipefail
mode=$1
case "$mode" in verify|core|all) ;; *) echo 'use verify, core or all' >&2; exit 2 ;; esac
output=$(realpath -m "$2")
mkdir "$output"
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export TMPDIR="$output/tmp" BLENDER_USER_CONFIG="$output/config"
export BLENDER_USER_EXTENSIONS="$output/extensions" XDG_CACHE_HOME="$output/cache"
mkdir "$TMPDIR" "$output/logs" "$output/evidence"
exec > >(tee "$output/logs/run.log") 2>&1
echo "RUN $mode"
python3 -B -c 'import sqlite3,sys;print(sys.version.split()[0],sqlite3.sqlite_version)'
if [[ "$mode" == verify ]]; then
    sha256sum -c --quiet SHA256SUMS
    echo "ARCHIVE $(wc -l < SHA256SUMS) hashed entries"
    src=$PWD
    python3 -B replay.py "$src" "$output"
    cmp "$output/edit-edges.json" evidence/edit-edges.json
    cmp "$output/replay.json" evidence/replay.json
    cp evidence/final.sqlite "$output/evidence/"
    python3 -B test_pattern.py "$output/evidence"
    cmp evidence/pattern-book.json "$output/evidence/pattern-book.json"
    cmp evidence/patterns.json "$output/evidence/patterns.json"
else
    src=$output
    python3 -B test_wardrobe.py "$output/runs" "$output/evidence"
    python3 -B test_pattern.py "$output/evidence"
    cmp evidence/requests.jsonl "$output/evidence/requests.jsonl"
    cmp evidence/pattern-book.json "$output/evidence/pattern-book.json"
fi
python3 -B rewear.py "$src/evidence" "$output/after" "$output/evidence/after-fit.json"
cmp evidence/after-fit.json "$output/evidence/after-fit.json"
python3 -B - "$output" <<'PY'
from measure import *
from test_wardrobe import inspect
import sys
d=Path(sys.argv[1])
demand(inspect(d/"after/pair.sqlite")==inspect(Path("evidence/rewear/pair.sqlite")), "post-edit pair")
print("REWEAR aligned cuffs reopened and shortage rejected")
PY
if [[ "$mode" == core ]]; then
    echo "CORE complete, Blender not requested"
    exit 0
fi
job() {
    local log=$1
    shift
    blender -b --factory-startup --threads 4 --disable-autoexec --python-exit-code 1 \
      --python "$@" > "$output/logs/$log.log" 2>&1 || {
        tail -25 "$output/logs/$log.log" >&2
        return 1
    }
    grep -E '^(BUILD |REOPEN |RENDER |BLENDER |SECTION |CUFF |Blender [0-9])' "$output/logs/$log.log"
}
book="$src/evidence/pattern-book.json"
job regenerate atelier.py -- build "$output/repeat" "$book"
cmp art/built.json "$output/repeat/built.json"
if [[ "$mode" == verify ]]; then
    job open atelier.py -- reopen "$src/art" "$book" "$output/reopened.json"
    cmp art/reopened.json "$output/reopened.json"
    job cuff cuff.py -- "$src" "$output/evidence/rewear"
else
    job build atelier.py -- build "$src/art" "$book"
    job render atelier.py -- render "$src/art" "$book"
    job cuff cuff.py -- "$src" "$output/evidence/rewear" --render
    python3 -B replay.py "$src" "$output"
fi
job section section.py -- "$src/art" "$output/evidence/section.json"
cmp evidence/section.json "$output/evidence/section.json"
cmp evidence/rewear/cuff-section.json "$output/evidence/rewear/cuff-section.json"
if [[ "$mode" == all ]]; then
    python3 -B figures.py "$output"
fi
python3 -B - "$src" "$output" "$mode" <<'PY'
from pathlib import Path
import sys
from measure import read, summarize, demand
from audit_art import analyze, image_stats
src, work=map(Path,sys.argv[1:3])
out=work/"evidence"
analyze(src,work/"repeat",out)
if sys.argv[3]=="verify":
    for name in ("mcp.json","blender.json"):
        demand(read(out/name) == read(src/"evidence"/name), name)
    # Verify the ledger by replay. Full concurrent writers run in core and all.
    from shutil import copyfile
    copyfile(src/"evidence/wardrobe.json",out/"wardrobe.json")
demand(summarize(out), "missing observations")
demand((out/"results.csv").read_bytes()==Path("evidence/results.csv").read_bytes(),"case list")
demand(len(image_stats((src/"evidence/rewear").glob("*.png")))==1,"cuff render")
print("ART 9 Blender files + 9 MCP inventories, 21 main renders, 1 cuff render, 6 charts")
print("DONE",sys.argv[3])
PY
