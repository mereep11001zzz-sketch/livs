import numpy as np,json
from pathlib import Path
import base_r04 as base,dynamics_energy as energy,dynamics_pv as pv
from run import geometry
out=dict(scope='semi-discrete structural tests, global constrained prototype only',runs=[],checks=[])
def ck(n,v):out['checks'].append(dict(name=n,passed=bool(v)))
for lev in (2,3,4):
 m=geometry(lev,1250000);om=40/1250000
 for mode in ('steady','moving','perturbed'):
  M=pv.Model(m,om);h,u,b,_=M.exact(0,'steady' if mode=='perturbed' else mode)
  if mode=='perturbed':
   p=m['p'];h+=25*p[:,0]*p[:,1];u+=2*np.cross([.2,.7,.1],p)
  z=M.vert(u);q=(z+M.f)/h;a,c=M.a,M.b;A=M.A
  F=M.L*np.sum((u[a]+u[c])*.5*M.n,axis=1)*(h[a]+h[c])*.5
  wanted=-(M.B@(F*(q[a]+q[c])*.5))
  zscale=np.linalg.norm(wanted)+1e-30
  e=lambda d,w:float(abs(np.dot(A*(energy.g*(h+b)+.5*np.sum(u*u,axis=1)),d)+np.sum(A[:,None]*h[:,None]*u*w))/(np.sum(abs(A*(energy.g*(h+b)+.5*np.sum(u*u,axis=1))*d))+np.sum(abs(A[:,None]*h[:,None]*u*w))+1e-30))
  for mod in (base,energy,pv):
   Mod=mod.Model(m,om);d,w=Mod.rhs(h,u,b);zd=A*Mod.vert(w)
   ps=float(abs(np.dot(q,zd)-.5*np.dot(A*q*q,d))/(np.sum(abs(q*zd))+.5*np.sum(abs(A*q*q*d))+1e-30))
   loc=float(np.linalg.norm(zd-wanted)/zscale);ee=e(d,w)
   out['runs'].append(dict(level=lev,case=mode,method=mod.__name__,energy_tendency_residual=ee,enstrophy_tendency_residual=ps,local_circulation_flux_residual=loc))
   if mod is pv:ck(f'{lev} {mode} energy',ee<1e-10);ck(f'{lev} {mode} enstrophy',ps<1e-10);ck(f'{lev} {mode} circulation',loc<1e-8)
  # same state and mass flux, bad PV face rule: discrete enstrophy cancellation must break.
  zd_bad=-(M.B@(F*q[a]))
  d=-(M.B@F)/A
  ps_bad=float(abs(np.dot(q,zd_bad)-.5*np.dot(A*q*q,d))/(np.sum(abs(q*zd_bad))+.5*np.sum(abs(A*q*q*d))+1e-30))
  out['runs'].append(dict(level=lev,case=mode,method='upstream-single-side-control',enstrophy_tendency_residual=ps_bad))
  ck(f'{lev} {mode} single side failure',ps_bad>1e-7)
out.update(passed=sum(r['passed'] for r in out['checks']),failed=sum(not r['passed'] for r in out['checks']))
Path('TENDENCY-RESULTS.json').write_text(json.dumps(out,indent=2)+'\n')
print(out['passed'],out['failed'])
