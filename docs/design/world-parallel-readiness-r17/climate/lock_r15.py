import json,hashlib
from pathlib import Path
P=Path(__file__).parent;old=P.parent.parent/'parallel-r14/climate'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
prev=json.load(open(old/'TRACK-MANIFEST.json'));manifest={x['path']:x for x in prev['files']};rows=[]
for n in sorted(manifest):
 a=old/n;assert h(a)==manifest[n]['sha256'],n; b=P/n
 rows.append(dict(path='parallel-r14/climate/'+n,sha256=h(a),bytes=a.stat().st_size,copied_unchanged=b.exists() and h(a)==h(b)))
for n in ['PLAN.json','DYNAMIC-GATES.json','GATES-FROZEN.json']+[f'{k}-wave_{s}.json' for k in ['REF','FINE'] for s in 'ABC']:assert h(old/n)==h(P/n)
(P/'SOURCE-LOCK.json').write_text(json.dumps(dict(prior=rows,parent_manifest_sha256=h(old/'TRACK-MANIFEST.json'),external_compute=False,reference='R14 frozen 15 independent spectral solves, no new external model run'),indent=2)+'\n')
