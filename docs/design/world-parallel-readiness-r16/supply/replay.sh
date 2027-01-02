#!/bin/sh
set -eu
cd "$(dirname "$0")"
export R16_OUTPUT="$PWD/replay"
export OPENBLAS_NUM_THREADS=1
export MPLCONFIGDIR=/tmp/r16-replay-mpl
mkdir -p "$R16_OUTPUT"
python geometry.py
python uncertainty.py
python negative.py
python dynamics.py
python hidden.py
python aggregate.py
python analyze.py
python - <<'PY'
from pathlib import Path
import json,hashlib
d=Path('.');r=d/'replay';rows=[]
for p in sorted(r.iterdir()):
 if p.is_file():
  q=d/p.name;rows.append(dict(path=p.name,exact=q.read_bytes()==p.read_bytes(),sha256=hashlib.sha256(q.read_bytes()).hexdigest()))
assert all(x['exact'] for x in rows),[x for x in rows if not x['exact']]
(d/'REPLAY-CHECK.json').write_text(json.dumps(rows,indent=2)+'\n');print(len(rows))
PY
