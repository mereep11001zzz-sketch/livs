#!/bin/sh
set -eu
cd "$(dirname "$0")"
export R19_OUTPUT="$PWD/replay"
export PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1
export MPLCONFIGDIR=/tmp/r19-replay-mpl
mkdir -p "$R19_OUTPUT"
python face_model.py
python uncertainty.py
python routing.py
python finite.py
python refine.py
python analyze.py
python - <<'PY'
from pathlib import Path
import hashlib,json
d=Path('.');r=d/'replay';rows=[]
for p in sorted(r.iterdir()):
 if p.is_file():
  q=d/p.name;rows.append(dict(path=p.name,exact=q.read_bytes()==p.read_bytes(),sha256=hashlib.sha256(q.read_bytes()).hexdigest()))
assert all(x['exact'] for x in rows),[x for x in rows if not x['exact']]
(d/'REPLAY-CHECK.json').write_text(json.dumps(rows,indent=2)+'\n');print(len(rows))
PY
