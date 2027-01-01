import json,hashlib
from pathlib import Path
P=Path(__file__).parent;R=P.parent.parent;old=R/'parallel-r12/climate'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=[]
copy=['base_r04.py','run.py','local.py','local_adjoint.py','moment_refined.py','moment_dual.py','moment_quadratic.py','curl.py','curl_dual.py','curl_quadratic.py','spectral.py','moment.py','DYNAMIC-GATES.json','GATES-FROZEN.json']+[f'{a}-wave_{b}.json' for a in ['REF','FINE'] for b in 'ABC']
for name in copy+['TRACK-SUMMARY.json','TRACK-MANIFEST.json','SOURCE-LOCK.json','NUM-wave_B-5-1250000-R12-1-normal.json','NUM-wave_B-4-1250000-R12Q-1-normal.json','NUM-wave_C-4-1250000-R12Q-1-normal.json']:
 a=old/name;b=P/name;assert name not in copy or h(a)==h(b),name;rows.append(dict(path='parallel-r12/climate/'+name,sha256=h(a),bytes=a.stat().st_size,copy=name in copy))

(P/'SOURCE-LOCK.json').write_text(json.dumps(dict(prior=rows,external_compute=False,reference='R12 fixed R11/R10 independent spectral source and results reused unchanged; no new reference or published external execution claimed'),indent=2)+'\n')
