"""Independent original W125 EOS and archive readback (no step invocation)."""
from pathlib import Path
import numpy as np,json,hashlib
import moist125 as m
P=Path(__file__).parent; checks=[]
for p in sorted(P.glob('*-native-*.npz')):
    if p.name.startswith('w126-'):
        r=json.loads((P/'w126-baseline-review.json').read_text())['moist_runs'][1]
        h=100;expect=-r['net_v_change_kg_per_m']
    else:
        r=json.loads(p.with_suffix('.json').read_text());h=r['h'];expect=r['net']
    ar=np.load(p);stats=[]
    for name in ['initial','final']:
        v=ar[name];M,mx,mz,E,Q,W=np.moveaxis(v,-1,0);d=M-W
        z=h*(np.arange(M.shape[0])+.5)[:,None]
        I=E-.5*(mx*mx+mz*mz)/M-M*m.G*z-d*m.CVD*m.T0
        e=m.equilibrium(d,W,I)
        totals={k:float(x.sum()*h*h) for k,x in [('M',M),('W',W),('E',E),('d',d),('Q',Q),('v',e['v'])]}
        assert np.all(d>0) and np.all(W>=0) and np.all(Q>=0) and np.all(Q<=M)
        assert np.max(abs(e['v']+e['l']+e['i']-W))<1e-12
        stats.append(totals)
    cons=max(abs(stats[0][k]-stats[1][k])/max(1,abs(stats[0][k])) for k in ['M','W','E','d','Q'])
    net=stats[0]['v']-stats[1]['v'];err=abs(net-expect)
    assert cons<1e-12 and err<1e-5
    checks.append(dict(file=p.name,conservation_rel=cons,net_kg_per_m=net,error_vs_saved=err))
(P/'archive-audit.json').write_text(json.dumps(checks,indent=2)+'\n')
print('verified archives:',len(checks))
