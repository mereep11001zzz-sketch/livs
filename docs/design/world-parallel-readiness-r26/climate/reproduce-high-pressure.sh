#!/usr/bin/env bash
# Full cold high geometry re-solve (expensive), separate from selected replay.
set -euo pipefail
cd "$(dirname "$0")";tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
cp *.py PLAN.json DYNAMIC-GATES.json GATES-FROZEN.json HIGH-PRESSURE-DIAG.json "$tmp/";cd "$tmp"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LIVS_GEOM_CACHE="$tmp/pressure"
python - <<'PY'
import json,hashlib,os
from pathlib import Path
from geometry_cache import install,key
from compatible_schur_exact import AverageSchurExact
from run import geometry
install();m=geometry(5,1250000);M=AverageSchurExact(m,40/1250000);r=json.load(open('HIGH-PRESSURE-DIAG.json'))
p=Path(os.environ['LIVS_GEOM_CACHE'])/(key(m,True,.5)+'.npz')
assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
assert M.diag['solver_info']==0 and M.diag['dual_relative_residual']<=1e-8
print('cold high pressure CSR SHA and full dual gate: PASS')
PY
