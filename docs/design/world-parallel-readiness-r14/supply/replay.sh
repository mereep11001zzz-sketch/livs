#!/bin/sh
set -eu
cd "$(dirname "$0")"
export R14_OUTPUT="$PWD/replay"
export OPENBLAS_NUM_THREADS=1
export R14_REPLAY=1
python route.py
python controls.py
python numeric.py
python linear_regression.py
python - <<'PY'
from pathlib import Path
import hashlib,json
d=Path('.');r=d/'replay';names=sorted(p.name for p in r.iterdir() if p.name not in ('TIMING.json','route-monthly.tsv'))
rows=[dict(path=n,exact=(d/n).read_bytes()==(r/n).read_bytes(),sha256=hashlib.sha256((d/n).read_bytes()).hexdigest()) for n in names]
assert all(x['exact'] for x in rows)
(d/'REPLAY-CHECK.json').write_text(json.dumps(rows,indent=2)+'\n')
PY
