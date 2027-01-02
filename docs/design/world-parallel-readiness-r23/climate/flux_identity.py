"""Centered PV edge flux obeys the finite-volume potential-enstrophy identity.
Independent arbitrary h, q and oriented mass flux; no physical reference fields.
"""
import numpy as np,json
from pathlib import Path
from run import geometry
P=Path(__file__).parent;rows=[]
for lev in (2,3,4,5):
 m=geometry(lev,1250000);A=m['A'];B=m['B'];a=m['a'];b=m['b'];rng=np.random.default_rng(715+lev);h=1+.2*rng.random(len(A));q=rng.normal(size=len(A));F=rng.normal(size=len(a));d=-(B@F)/A
 for label,edge in [('centered',.5*(q[a]+q[b])),('upwind_negative',np.where(F>=0,q[a],q[b])),('wrong_sign_negative',-.5*(q[a]+q[b]))]:
  z=-(B@(F*edge))/A;x=A*q*z;y=-.5*A*q*q*d;scale=np.sum(abs(x)+abs(y));rows.append(dict(level=lev,cells=len(A),case=label,relative_enstrophy_tendency=float(abs(x.sum()+y.sum())/scale),mass_relative=float(abs(np.dot(A,d))/np.dot(A,abs(d))),vorticity_integral_relative=float(abs(np.dot(A,z))/np.dot(A,abs(z)))))
(P/'FLUX-IDENTITY.json').write_text(json.dumps(dict(rows=rows),indent=2)+'\n')
print(rows)
