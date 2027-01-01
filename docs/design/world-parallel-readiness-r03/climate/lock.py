import json,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent
prior=P.parents[1]/'parallel-r02'; rb=prior/'readback/restored'
man=json.loads((prior/'readback/PUBLICATION-MANIFEST.json').read_text())
lookup={x['path']:x for x in man['files']}
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
names=['climate/run.py','climate/GATES-FROZEN.json','climate/RESULTS.json','climate/REFINED-RESULTS.json','climate/GEOMETRY-CONTROLS.json','root/remap_bridge.py','root/refine_remap.py','root/REMAP-RESULTS.json','root/REMAP-REFINED.json','root/remap-level4-q8.npz','root/COUPLING-BOUNDARY.json']
rows=[]
for n in names:
 r=lookup[n];p=prior/n;assert H(p)==r['sha256'] and H(rb/n)==r['sha256'] and p.stat().st_size==r['bytes']
 if n in ['climate/run.py','climate/GATES-FROZEN.json']:assert H(P/p.name)==r['sha256']
 rows.append(r)
out=dict(parent_fixed_commit='75ac81981f2384b8651a85f1d55d7bccd2826445',archive_source='cd050112e99d2ce9844d7261a0243542024eba3b',checked=len(rows),records=rows)
(P/'SOURCE-LOCK.json').write_text(json.dumps(out,indent=2)+'\n');print('exact files',len(rows))
