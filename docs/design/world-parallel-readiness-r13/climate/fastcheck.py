import json,numpy as np
from pathlib import Path
from spectral import Spectral
from cell_reference import FastEval
P=Path(__file__).parent;M=Spectral(24);rng=np.random.default_rng(9823);p=rng.normal(size=(1024,3));p/=np.linalg.norm(p,axis=1)[:,None];p=np.vstack([p,np.array([[0,0,1.],[0,0,-1.],[1e-7,0,np.sqrt(1-1e-14)],[1e-7,0,-np.sqrt(1-1e-14)]])]);rows=[]
for name in ['wave_B','wave_C']:
 r=next(x for x in json.load(open(P/f'REF-{name}.json')) if x['L']==24 and x['rtol']==1e-11);coef=np.array(r['coefficient_real'])+1j*np.array(r['coefficient_imag']);a=FastEval(M,coef)(p);b=M.evaluate(coef,p).T;er=np.max(abs(a-b),axis=0);rows.append(dict(case=name,points=len(p),height_max_abs_m=float(er[0]),velocity_component_max_abs_m_s=float(max(er[1:])),max_abs=float(max(er)),criterion=1e-5,passed=bool(max(er)<1e-5)));print(rows[-1],flush=True)
(P/'FAST-REFERENCE-CHECKS.json').write_text(json.dumps(rows,indent=2)+'\n')
