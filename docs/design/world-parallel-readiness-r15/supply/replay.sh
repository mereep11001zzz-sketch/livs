#!/bin/sh
set -eu
cd "$(dirname "$0")"
export R15_OUTPUT="$PWD/replay"
export OPENBLAS_NUM_THREADS=1
export MPLCONFIGDIR=/tmp/r15-replay-mpl
mkdir -p "$R15_OUTPUT"
cp R14-BASELINE.json "$R15_OUTPUT/"
python test_geometry.py
python dynamics.py
python independent.py
python observation_budget.py
python grid_dynamics.py
set +e
python overflow-first.py
rc=$?
set -e
test "$rc" = 1
mv "$R15_OUTPUT/FINITE-OVERFLOW.json" "$R15_OUTPUT/FINITE-BELOW-SILL.json"
python overflow.py
python analyze.py
python - <<'PY'
from pathlib import Path
import hashlib,json
d=Path('.');r=d/'replay';rows=[]
for p in sorted(r.iterdir()):
 if p.is_file():
  q=d/p.name
  rows.append(dict(path=p.name,exact=q.read_bytes()==p.read_bytes(),sha256=hashlib.sha256(q.read_bytes()).hexdigest()))
assert all(x['exact'] for x in rows),[x for x in rows if not x['exact']]
(d/'REPLAY-CHECK.json').write_text(json.dumps(rows,indent=2)+'\n');print(len(rows))
PY
