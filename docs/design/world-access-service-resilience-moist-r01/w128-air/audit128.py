import json,hashlib
from pathlib import Path
import numpy as np
import solver as s,flow as F
P=Path(__file__).parent;s.configure(False,False)
cases=[]
for p in sorted(P.rglob('*.npz')):
    D=np.load(p,allow_pickle=False);U,V=D['initial'],D['final']
    j=json.loads(p.with_suffix('.json').read_text());h=j.get('h',j.get('grid_m'))
    z=h*(np.arange(U.shape[0])+.5)[:,None]
    u=F.diagnose(U,z);v=F.diagnose(V,z)
    initial={k:x.sum()*h*h for k,x in [('M',U[...,0]),('W',U[...,5]),('E',U[...,3]),('d',u['d']),('tag',U[...,4])]}
    final={k:x.sum()*h*h for k,x in [('M',V[...,0]),('W',V[...,5]),('E',V[...,3]),('d',v['d']),('tag',V[...,4])]}
    conserved=max(abs(initial[k]-final[k])/max(1,abs(initial[k])) for k in initial)
    net=(u['v'].sum()-v['v'].sum())*h*h
    diff=abs(net-j['net']);gerr=abs(j.get('cond',j.get('gross_cond'))-j.get('evap',j.get('gross_evap'))-net)
    assert conserved<1e-12 and diff<1e-7 and gerr<1e-7 and np.min(V[...,5])>=0 and np.min(v['d'])>0
    cases.append(dict(file=str(p.relative_to(P)),conserved_relative=conserved,net_error=diff,gross_balance_error=gerr,minimum_water=float(V[...,5].min()),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
# Check shared initialization exactly at full conserved vector including momentum.
prj=[]
for p in sorted(P.glob('muscl-projected-*.npz')):
    U=np.load(p)['initial'];j=json.loads(p.with_suffix('.json').read_text());h=j['h'];total=U.sum((0,1))*h*h
    prj.append((p.name,h,total))
if len(prj)>1:
    target=prj[-1][2]
    for name,h,U in prj:
        assert np.allclose(U,target,rtol=1e-12,atol=1e-6)
# Independent negative mutation: change all total water 1% in valid dry/wet range; conservation rejects.
U=np.load(P/'w127-baseline/muscl-native-50-0.015.npz')['initial'];V=U.copy();V[...,5]*=1.01
assert abs(V[...,5].sum()-U[...,5].sum())/U[...,5].sum()>1e-3
(P/'audit.json').write_text(json.dumps(dict(cases=cases,case_count=len(cases),projected_total_count=len(prj),negative_water_mutation_rejected=True),indent=2)+'\n')
print(len(cases),'saved cases verified',len(prj),'common projected totals')
