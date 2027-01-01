import json,hashlib
from pathlib import Path
P=Path(__file__).parent;R=P.parent.parent;old=R/'parallel-r11/climate'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=[]
copy=['base_r04.py','run.py','local.py','local_adjoint.py','moment_refined.py','curl.py','spectral.py','DYNAMIC-GATES.json','GATES-FROZEN.json']+[f'{a}-wave_{b}.json' for a in ['REF','FINE'] for b in 'ABC']
for name in copy+['TRACK-SUMMARY.json','TRACK-MANIFEST.json','SOURCE-LOCK.json','REFERENCE-COMPARISON.json','NUM-wave_B-5-1250000-R11-1-normal.json','NUM-wave_B-4-1250000-R11-1-normal.json','NUM-wave_C-4-1250000-R11-1-normal.json']:
 a=old/name;b=P/name;assert name not in copy or h(a)==h(b),name;rows.append(dict(path='parallel-r11/climate/'+name,sha256=h(a),bytes=a.stat().st_size,copy=name in copy))
a=R/'parallel-r10/climate/moment.py';assert h(a)==h(P/'moment.py');rows.append(dict(path='parallel-r10/climate/moment.py',sha256=h(a),bytes=a.stat().st_size,copy=True))
(P/'SOURCE-LOCK.json').write_text(json.dumps(dict(prior=rows,external_compute=False,reference='R11 frozen independent spectral source and results reused unchanged; no new reference or published external execution claimed'),indent=2)+'\n')
