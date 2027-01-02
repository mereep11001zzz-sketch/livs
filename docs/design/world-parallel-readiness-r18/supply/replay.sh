#!/bin/sh
set -eu
cd "$(dirname "$0")"
export R18_OUTPUT="$PWD/replay"
export PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1
export MPLCONFIGDIR=/tmp/r18-replay-mpl
mkdir -p "$R18_OUTPUT"
python model.py
python topology_audit.py
python routing.py
python discrete.py
python controls.py
python fine.py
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
