"""Moving material control-volume Euler CONTACT ONLY benchmark, periodic 1D.
Interface speed/pressure recovered from neighboring conserved states at every step.
Only exact equal-pressure equal-normal-velocity Riemann subproblem is implemented;
rejects acoustic or shear/noncontact perturbations, does not impose velocity after t0.
"""
import numpy as np, json, sys
import flow as F, solver as S
from pathlib import Path
P=Path(__file__).parent
L=3200.; END=14.4; S.configure(False)
def primitives(U):
 d=F.diagnose(U,0.)
 return d
def initial(kind,vel):
 f=[.004,.035] if kind=='wet' else [0.,0.]
 return F.init_from_pressure(np.array([1.05,1.18]),np.array([vel,vel]),0.,100000.,np.array([.25,.75]),f,0.)
# off-grid contact, equal length but nonaligned interfaces.
edges0=np.array([137.,1737.,3337.])
def sample(edges,avg,n):
 dx=L/n
 # periodic overlap, no mixing or EOS of aggregate retained state
 ans=np.zeros((n,avg.shape[-1]))
 for k in range(-3,4):
  le=edges[:-1]+k*L;ri=edges[1:]+k*L
  a=np.arange(n)*dx;b=a+dx
  w=np.maximum(0.,np.minimum(b[:,None],ri)-np.maximum(a[:,None],le))
  ans+=w@avg/dx
 return ans
def faces(avg):
 d=primitives(avg);p=d['p'];u=d['u']
 # exact contact Riemann branch, not generic acoustic solver.
 if np.max(np.abs(p-np.roll(p,1)))>1e-6 or np.max(np.abs(u-np.roll(u,1)))>1e-8 or np.max(np.abs(d['w']))>1e-10:
  raise ValueError('noncontact: pressure/velocity jump outside specialized Riemann branch')
 return .5*(u+np.roll(u,1)), .5*(p+np.roll(p,1)),d
def lag_step(edges,X,dt):
 vol=np.diff(edges);avg=X/vol[:,None];u,p,d=faces(avg)
 # moving control-volume Euler flux F-wU: mass and total water zero, momentum p, energy p*u.
 flux=np.zeros_like(X);flux[:,1]=p;flux[:,3]=p*u
 z=X-dt*(np.roll(flux,-1,axis=0)-flux)
 e=edges+dt*np.r_[u,u[0]]
 if np.any(np.diff(e)<=0):raise ValueError('inverted material parcel')
 if abs(e[-1]-e[0]-L)>1e-8:raise ValueError('periodic length error')
 return e,z,float(np.max(abs(p*u)))
def phase(U):
 d=primitives(U);return np.stack([d['v'],d['l'],d['i']],axis=-1)
def face_state(U):
 d=primitives(U)
 return np.stack([d[k] for k in ('M','u','w','p','q','f')]+[d['l']/np.maximum(d['l']+d['i'],1e-100)],0)
def flat_step(U,dt,dx,scheme):
 # Actual fixed Euler flux in W128 convention.
 Z=face_state(U);W=np.roll(Z,-1,axis=1)
 if scheme=='MC':
  diff=Z-np.roll(Z,1,axis=1);dr=np.roll(Z,-1,axis=1)-Z
  slopes=F.b.mc(diff,dr);slopes[4:]=0
  # W127 bounded fraction slope
  slopes[5]=F.b.mc(diff[5],dr[5]);Z0=Z+.5*slopes;W=np.roll(Z-.5*slopes,-1,axis=1);Z=Z0
 flux,info=F.flux(Z,W,0.,0)
 V=U-dt/dx*(flux-np.roll(flux,1,axis=0))
 pv=phase(U)[:,0];pv_adv=pv-dt/dx*(info['phase'][:,1]-np.roll(info['phase'][:,1],1))
 pp=phase(V)[:,0];s=pv_adv-pp
 return V,np.array([np.maximum(s,0).sum()*dx,np.maximum(-s,0).sum()*dx])
def run(h,dt,kind,vel,scheme):
 n=int(L/h);nstep=round(END/dt);U=initial(kind,vel);e=edges0.copy();X=U*np.diff(e)[:,None]
 init=sample(e,U,n);true0=(phase(U)*np.diff(e)[:,None]).sum(0)
 norm=np.maximum(abs(X.sum(0)),1.);C=init.copy()
 if scheme!='retained':p0=phase(C)[:,0].sum()*h
 else:p0=true0[0]
 gp=np.zeros(2);pmax=umax=err=0.;work=0.;track=[]
 for it in range(nstep):
  if scheme=='retained':
   old=phase(X/np.diff(e)[:,None])*np.diff(e)[:,None]
   e,X,pw=lag_step(e,X,dt);work=max(work,pw)
   avg=X/np.diff(e)[:,None];d=primitives(avg)
   new=phase(avg)*np.diff(e)[:,None];delta=old[:,0]-new[:,0]
   # local material phase, no mixing; source separate from advective overlap
   gp+=np.array([np.maximum(0.,delta).sum(),np.maximum(0.,-delta).sum()])
   total=X.sum(0)
  else:
   # first-order in time intentionally specified to isolate phase transport;
   # MC reconstruction enabled separately, no W127 RK2 claim.
   C,gg=flat_step(C,dt,h,scheme);gp+=gg;d=primitives(C);total=C.sum(0)*h
  pmax=max(pmax,float(np.max(abs(d['p']-100000.))));umax=max(umax,float(np.max(abs(d['u']-vel))));err=max(err,float(np.max(abs(total-(init.sum(0)*h))/norm)))
 if scheme=='retained':
  C=sample(e,X/np.diff(e)[:,None],n);pp=sample(e,phase(X/np.diff(e)[:,None]),n)
 else:pp=phase(C)
 ref=sample(edges0+vel*END,U,n);truth=sample(edges0+vel*END,phase(U),n)
 net=p0-pp[:,0].sum()*h
 res=dict(h=h,dt=dt,kind=kind,velocity=vel,scheme=scheme,steps=nstep,conservation=err,pressure_max=pmax,velocity_max=umax,gross_cond=gp[0],gross_evap=gp[1],net=net,gross_net_error=abs(net-gp[0]+gp[1]),true_vapor_error=true0[0]-pp[:,0].sum()*h,water_l1=np.mean(abs(C[:,5]-ref[:,5])),vapor_l1=np.mean(abs(pp[:,0]-truth[:,0])),minimum_phase=pp.min(),max_face_pressure_work_W_m2=work)
 assert err<1e-9 and res['gross_net_error']<1e-6 and pp.min()>=-1e-12
 return res,(C,pp,ref,truth)
if __name__=='__main__':
 rows=[];arr={}
 for h in [200,100,50]:
  for factor in [1,.5]:
   dt=.06*h/200*factor
   for scheme in ['donor','MC','retained']:
    r,a=run(h,dt,'wet',20.,scheme);rows.append(r);arr[f'{h}_{factor}_{scheme}']=np.stack([a[0][:,5],a[1][:,0],a[2][:,5],a[3][:,0]],-1);print(r,flush=True)
 for kind,v in [('dry',20.),('wet',-20.),('wet',0.)]:
  r,a=run(100,.03,kind,v,'retained');rows.append(r);print(r,flush=True)
 np.savez_compressed(P/'profiles.npz',**arr)
 (P/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
