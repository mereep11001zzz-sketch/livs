#!/usr/bin/env bash
set -euo pipefail
R=$(cd "$(dirname "$0")" && pwd)
C=$(realpath "$1"); O=$(realpath -m "$2"); N=${3:-general-blocked23}
mkdir -p "$O"
python - "$R" "$C" <<'PY'
import sys,pathlib,json,hashlib
r,c=map(pathlib.Path,sys.argv[1:])
for f in json.loads((r/'NATIVE-INPUT-LOCK.json').read_text())['files']:
 p=c/f['path']; assert p.stat().st_size==f['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256'],p
PY
cmp "$R/src/support_render23.hpp" "$C/w142-r23/src/support_render23.hpp"
g++ -std=c++17 -O2 -I"$R/src" "$R/src/approach_bench23.cpp" -o "$O/bench"
R23_ENDPOINT_ONLY=1 "$O/bench" "$C/evidence/$N/render-ledger.tsv" "$O/result" "$C/evidence/$N/fixture.txt"
python - "$O/result" "$C/evidence/$N" <<'PY'
import sys,pathlib,hashlib,json
o,c=map(pathlib.Path,sys.argv[1:])
pp=sorted(o.glob('frame-*.ppm'),key=lambda p:int(p.stem.split('-')[-1]))
assert len(pp)==2
results=[]
for x,y in zip(pp,[c/'render-first.ppm',c/'render-last.ppm']):
 assert x.read_bytes()==y.read_bytes(), x
 results.append({'frame':x.name,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()})
(o/'endpoint-verification.json').write_text(json.dumps(results,indent=2)+'\n')
PY
