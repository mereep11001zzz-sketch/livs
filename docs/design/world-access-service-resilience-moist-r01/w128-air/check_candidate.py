import json,time
from pathlib import Path
import numpy as np
import solver as s,flow as f,moist125 as m,air124_wall as b
out=Path(__file__).parent
rng=np.random.default_rng(127)
d=rng.uniform(.6,1.3,2048);w=rng.uniform(0,.04,2048);t=rng.uniform(205,345,2048)
v=np.minimum(m.rsat(t),w);l=np.where(t>=m.T0,w-v,0);i=w-v-l;U=m.internal(t,d,v,l,i)
A=s.orig_eq(d,w,U);B=s.eq(d,w,U)
eqerr=[float(np.max(abs(a-b))) for a,b in zip(A,B)]
p=m.pressure(t,d,v);A=s.orig_mix(d+w,p,w/(d+w));B=s.mix(d+w,p,w/(d+w))
mixerr=[float(np.max(abs(a-b))) for a,b in zip(A,B)]
# Added full dry regression on all 1200 steps, W126 actual frozen comparator
import candidate
s.highfaces=candidate.superfaces
s.configure(True);a=f.refs(24,48,dx=100,dz=100,lapse=.013)
dry=b.initial_wave(a);U=np.concatenate([dry,np.zeros(dry.shape[:-1]+(1,))],-1)
maxdiff=0.
for j in range(1200):
    U,L,fb=s.step(U,a,.045,True);dry,_=b.step(dry,a,.045);maxdiff=max(maxdiff,float(np.max(abs(dry-U[...,:5]))))
# sharp moisture discontinuity positivity test on complete conserved step
a=f.refs(8,16,dx=200,dz=200,lapse=.0065);z=a['zc'][:,None]
M,u,v,p,q=b.primitive(b.initial(a),z)
ff=np.broadcast_to(np.where(np.arange(16)<8,0.,.035),M.shape)
X=f.init_from_pressure(M,1.5+u,v,p,q,ff,z);a0=f.totals(X,a);fallback=0;minimum=1.
for j in range(120):
    X,L,fb=s.step(X,a,.06,True);fallback+=fb;minimum=min(minimum,float(X[...,5].min()))
a1=f.totals(X,a);cons=max(abs(a1[k]-a0[k])/max(1,abs(a0[k])) for k in ('M','W','E','d','tag'))
res=dict(eqerr=eqerr,mixerr=mixerr,dry_maxdiff=maxdiff,dry_exact=bool(np.array_equal(U[...,:5],dry)),dry_zero_water=bool(np.all(U[...,5]==0)),dry_steps=1200,sharp_minimum_water=minimum,sharp_conservation=cons,sharp_fallback_steps=fallback,sharp_steps=120)
assert eqerr[0]<1e-9 and max(eqerr[1:])<1e-10 and mixerr[0]<1e-5 and mixerr[3]<1e-8 and maxdiff==0 and minimum>=0 and cons<1e-12
(out/'checks-superbee.json').write_text(json.dumps(res,indent=2)+'\n');print(res)
