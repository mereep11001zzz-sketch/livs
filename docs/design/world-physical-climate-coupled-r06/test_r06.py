"""Analytic reduced radiation, convection, saturation, diffusion controls."""
import numpy as np,json
from atmosphere import *
from coupled import Grid
from pathlib import Path
results=[]
def rec(name,passed,**kw):results.append({'name':name,'pass':bool(passed),**{k:float(v) for k,v in kw.items()}})
shape=(2,3);m=[np.full(shape,v) for v in (4000.,4000.,2200.)];q=[np.full(shape,v) for v in (15.,3.,.3)]
T=[np.full(shape,v) for v in (18.,-15.,-45.)];S=rad(np.full(shape,25.))
for mode in ['grey','band']:
 d,o,h=longwave(T,q,m,S,mode)
 err=np.max(abs((S-d)-o-h.sum(0)));rec(mode+' closed flux',err<1e-10,residual=err)
 d0,o0,h0=longwave(T,q,m,S,mode,transparent=True);rec(mode+' transparent',np.array_equal(o0,S) and not np.any(h0) and not np.any(d0),OLR=o0.mean())
 d1,o1,h1=longwave(T,q,m,S,mode,opaque=True);rec(mode+' opaque boundary',np.max(abs(d1-rad(T[0])))<1e-10 and np.max(abs(o1-rad(T[-1])))<1e-10,down=d1.mean(),OLR=o1.mean())
 ds,os,hs=longwave(T,[v*2 for v in q],m,S,mode);rec(mode+' added vapor cool column attenuates surface OLR',bool(np.all(os<o)),OLR_dry=o.mean(),OLR_wet=os.mean())
 # wrong signed outgoing flux must fail the conservation check
 rec(mode+' negative flux control detected',np.max(abs((S-d)+o-h.sum(0)))>1.,error=np.max(abs((S-d)+o-h.sum(0))))
# analytic isolated one grey layer
z=np.zeros(shape);ma=[m[0],z,z];qa=[q[0],z,z]
d,o,h=longwave(T,qa,ma,S,'grey');e=1-np.exp(-(1.71-np.log(1-.82)+.037*qa[0]))
rec('single grey layer analytic',np.max(abs(o-((1-e)*S+e*rad(T[0]))))<1e-10 and np.max(abs(d-e*rad(T[0])))<1e-10,error=np.max(abs(o-((1-e)*S+e*rad(T[0])))))
# stable dry static profile (constant temperatures, increasing gz)
A=np.array([x*1000*10 for x in m]);Q=np.zeros_like(A)
a,b,s=vertical(A,Q,m,21600);rec('stable column exact rest',np.array_equal(a,A) and np.array_equal(b,Q) and sum(s)==0,swap=sum(s))
A=np.array([x*1000*t for x,t in zip(m,[50.,-40.,-90.])]);Q=np.stack(q)
a,b,s=vertical(A,Q,m,21600);err=np.max(abs((a+LV*b).sum(0)-(A+LV*Q).sum(0)));wr=np.max(abs(b.sum(0)-Q.sum(0)))
rec('unstable moist static equal volume exchange',sum(s)>0 and err<1e-6 and wr<1e-11 and b.min()>=0,swap=sum(s),energy_residual=err,water_residual=wr)
A=np.array([x*1000*t for x,t in zip(m,[15.,-20.,-55.])]);Q=np.stack([2*saturation(t,p,x) for t,p,x in zip([15.,-20.,-55.],PRESSURES,m)])
a,b,p=condense(A,Q,m,21600);err=np.max(abs((a+LV*b).sum(0)-(A+LV*Q).sum(0)));wr=np.max(abs(b.sum(0)+p.sum(0)-Q.sum(0)))
rec('saturated profile precipitates with latent recovery',p.min()>0 and err<1e-6 and wr<1e-11,energy_residual=err,water_residual=wr)
# Unsaturated lower/mid/upper should stay dry exactly.
A=np.array([x*1000*t for x,t in zip(m,[15.,-20.,-55.])]);Q=np.zeros_like(A)
a,b,p=condense(A,Q,m,21600);rec('dry column no precipitation',not p.any() and np.array_equal(A,a) and np.array_equal(Q,b))
g=Grid(15,30,21600);imp=np.zeros((15,30));imp[7,15]=1
boost=g.diffusion(imp,160000);small=g.diffusion(imp,160000*(1250/6371)**2)
rec('spherical diffusion shared flux and dimensional sensitivity',abs(boost.sum()-1)<1e-12 and abs(small.sum()-1)<1e-12 and boost.min()>-1e-12 and small.min()>-1e-12 and small.max()>boost.max(),highK_peak=boost.max(),scaledK_peak=small.max(),highK_mass_error=abs(boost.sum()-1),scaledK_mass_error=abs(small.sum()-1))
r={'fixture_count':len(results),'limited_all_pass':all(x['pass'] for x in results),'results':results};Path('test-r06.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
