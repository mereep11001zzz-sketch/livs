#!/bin/bash
set -euo pipefail
P="$(cd "$(dirname "$0")/.." && pwd)"; R="${1:-$P/readback/restored}"; T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
bash "$R/cpu-render/replay-projection.sh" "$R/contract" "$T" A-main19
python - "$T" "$R" <<'PY'
import json,hashlib,sys
from pathlib import Path
T,R=map(Path,sys.argv[1:]);expected=json.loads((R/'cpu-render/results/recovered-verification.json').read_text())
for n,x in expected['files'].items():
 f=T/'result'/n;assert x['exact'] and hashlib.sha256(f.read_bytes()).hexdigest()==x['sha256'],n;print('Recovered exact',n)
PY
