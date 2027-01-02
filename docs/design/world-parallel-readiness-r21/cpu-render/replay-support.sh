#!/usr/bin/env bash
set -euo pipefail
R="$(cd "$(dirname "$0")" && pwd)"; C="$(realpath "${1:?R21 contract directory}")"; O="$(realpath -m "${2:?output directory}")"; N="${3:-support-late-recovery21}"
python - "$R/NATIVE-INPUT-LOCK.json" "$C" <<'PY'
from pathlib import Path
import json,hashlib,sys
for x in json.load(open(sys.argv[1]))['files']:
 p=Path(sys.argv[2])/x['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256'],p
PY
cmp "$R/src/support_render.hpp" "$C/w142-r21/src/support_render.hpp"
mkdir -p "$O";g++ -std=c++17 -O2 -I"$R/src" "$R/src/support_bench.cpp" -o "$O/bench"
R21_ENDPOINT_ONLY=1 "$O/bench" "$C/evidence/$N/render-ledger.tsv" "$O/result"
python - "$C/evidence/$N" "$O/result" <<'PY'
from pathlib import Path
import csv,json,hashlib,sys
C,O=map(Path,sys.argv[1:]);r=list(csv.DictReader((C/'render-ledger.tsv').open(),delimiter='\t'));v=json.load(open(O/'checks.json'));assert v['errors']==0
x=[]
for t,f in [(r[0]['tick'],'render-first.ppm'),(r[-1]['tick'],'render-last.ppm')]:
 a=(O/('frame-'+t+'.ppm')).read_bytes();b=(C/f).read_bytes();assert a==b;x.append({'native':f,'sha256':hashlib.sha256(a).hexdigest()})
(O/'endpoint-verification.json').write_text(json.dumps({'endpoint_ppm_exact':len(x),'files':x},indent=2)+'\n')
PY
