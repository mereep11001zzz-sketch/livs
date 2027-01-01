"""Analytical constant-speed rain transport, profile and arrival controls.
MUSCL-Hancock is evaluated independently; not yet used in nonlinear warm column."""
import numpy as np,json
rows=[];arrays={}
for n in [40,80,160,320]:
 for cfl in [.4,.2]:
  for duration in [240.,400.]:
   for mode in ['donor','MUSCL']:
    dz=2400/n;edges=np.arange(n+1)*dz;v=4.;steps=int(np.ceil(duration/(cfl*dz/v)));dt=duration/steps;C=v*dt/dz
    q=np.maximum(0,np.minimum(edges[1:],1880)-np.maximum(edges[:-1],1480));q0=q.copy();ground=0.;minq=0.;mass0=q.sum();first_time=None
    for s in range(steps):
     if mode=='donor':out=C*q
     else:
      past=np.r_[q[0],q[:-1]];future=np.r_[q[1:],0.]
      dl=q-past;dr=future-q
      slope=np.where(dl*dr>0,np.sign(dl)*np.minimum(np.minimum(2*abs(dl),2*abs(dr)),.5*abs(dl+dr)),0.)
      # Downward velocity: donor lower face, prediction over half step.
      out=C*np.maximum(q-.5*(1-C)*slope,0.)
      out=np.minimum(out,q)
     q-=out;q[:-1]+=out[1:];ground+=out[0];minq=min(minq,float(q.min()))
     if ground>1e-5 and first_time is None:first_time=(s+1)*dt
    exact=np.maximum(0,np.minimum(edges[1:],1880-v*duration)-np.maximum(edges[:-1],1480-v*duration));eg=float(mass0-exact.sum());err=float(np.sum(abs(q-exact))/mass0)
    a={'n':n,'cfl':C,'duration':duration,'mode':mode,'L1_relative':err,'ground':float(ground),'expected_ground':eg,'ground_error':float(ground-eg),'mass_error':float(abs(q.sum()+ground-mass0)),'minq':minq,'first_ground_above_1e_5_s':first_time,'analytic_arrival_s':370}
    rows.append(a);arrays[f'{n}-{cfl}-{duration}-{mode}']=np.stack([q0,q,exact])
    print(n,cfl,duration,mode,err,ground-eg)
np.savez_compressed('sedimentation-profiles.npz',**arrays)
out={'rows':rows,'conservation_all':all(r['mass_error']<1e-10 and r['minq']>=-1e-12 for r in rows),'scope':'Linear constant-speed; no nonlinear rain flux qualification.'}
json.dump(out,open('sedimentation-results.json','w'),indent=2)
