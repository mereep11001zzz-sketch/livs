import json,hashlib
from pathlib import Path
P=Path(__file__).parent;R=P.parent.parent;old=R/'parallel-r13/climate'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=[];copy=['base_r04.py','run.py','local.py','local_adjoint.py','moment.py','moment_refined.py','moment_dual.py','moment_quadratic.py','curl.py','curl_dual.py','curl_quadratic.py','spectral.py','cell_moments.py','cell_reference.py','compatible.py','compatible_schur.py','compatible_reduced.py','curl_compatible.py','curl_reduced.py','DYNAMIC-GATES.json','GATES-FROZEN.json']+[f'{a}-wave_{b}.json' for a in ['REF','FINE'] for b in 'ABC']
for n in copy+['TRACK-SUMMARY.json','TRACK-MANIFEST.json','SOURCE-LOCK.json','NUM-wave_B-5-1250000-R13A-1-normal.json','NUM-wave_B-4-1250000-R13A-1-normal.json','NUM-wave_C-4-1250000-R13A-1-normal.json','PRESSURE-5-R13A.json','PRESSURE-4-R13S.json']:
 a=old/n;b=P/n;assert n not in copy or h(a)==h(b),n;rows.append(dict(path='parallel-r13/climate/'+n,sha256=h(a),bytes=a.stat().st_size,copy=n in copy))
(P/'SOURCE-LOCK.json').write_text(json.dumps(dict(prior=rows,external_compute=False,reference='R13 fixed R10/R11 15 independent spectral solves; no external benchmark execution'),indent=2)+'\n')
