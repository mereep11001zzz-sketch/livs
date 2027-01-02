"""Independent global nonlinear SW solver, Cartesian advective form on spherical harmonic scalar transforms.
Gauss-Legendre quadrature with dealiased longitude, DOP853 complex coefficients. No LIVS imports.
"""
import json,sys,time
from pathlib import Path
import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.special import sph_harm_y
from scipy.integrate import solve_ivp
P=Path(__file__).parent;C=json.load(open(P/'PLAN.json'));S=C['S'];g=C['gravity'];axis=np.array(C['axis']);axis/=np.linalg.norm(axis)
def initial(p,c):
 mu=p@axis;u=c['U'];phi=c['phase'];e=np.array([np.cos(phi),np.sin(phi),.27]);e/=np.linalg.norm(e);f=np.cross(axis,e);f/=np.linalg.norm(f);e=np.cross(f,axis)
 a=p@e;b=p@f;h=3000-(S*u+.5*u*u)*mu*mu/g+c['Hpert']*(a*a-b*b+.32*a*mu)
 v=u*np.cross(axis,p)+c['Vpert']*(e-a[...,None]*p+.3*np.cross(p,b[...,None]*e+a[...,None]*f))
 return np.concatenate([h[...,None],v],axis=-1)
class Spectral:
 def __init__(self,L):
  self.L=L;self.nt=2*L+2;self.nl=4*L+4;x,w=leggauss(self.nt);self.theta=np.arccos(x);self.w=w;self.lam=np.arange(self.nl)*2*np.pi/self.nl
  th,la=np.meshgrid(self.theta,self.lam,indexing='ij');s=np.sin(th);c=np.cos(th);cl=np.cos(la);sl=np.sin(la);self.sin=s
  self.p=np.stack([s*cl,s*sl,c],axis=-1);self.et=np.stack([c*cl,c*sl,-s],axis=-1);self.el=np.stack([-sl,cl,0*sl],axis=-1)
  self.Y=[];self.Yt=[];self.Q=[];self.slices=[];start=0
  for m in range(L+1):
   l=np.arange(m,L+1);a,d=sph_harm_y(l[None,:],m,self.theta[:,None],0.,diff_n=1);a=a.real;d=d[...,0].real
   self.Y.append(a);self.Yt.append(d);self.Q.append(2*np.pi*w[:,None]*a);self.slices.append(slice(start,start+len(l)));start+=len(l)
  self.K=start;self.mu=self.p@axis
 def analysis(self,a):
  # field first: F x latitude x longitude
  z=np.fft.rfft(a,axis=-1)/self.nl;out=np.empty((len(a),self.K),complex)
  for m,k in enumerate(self.slices):out[:,k]=z[:,:,m]@self.Q[m]
  return out
 def synth(self,c,deriv=False):
  z=np.zeros((len(c),self.nt,self.nl//2+1),complex)
  if deriv:zt=np.zeros_like(z);zl=np.zeros_like(z)
  for m,k in enumerate(self.slices):
   a=c[:,k]@self.Y[m].T;z[:,:,m]=a
   if deriv:zt[:,:,m]=c[:,k]@self.Yt[m].T;zl[:,:,m]=1j*m*a
  q=np.fft.irfft(z,axis=-1)*self.nl
  if not deriv:return q
  dt=np.fft.irfft(zt,axis=-1)*self.nl;dl=np.fft.irfft(zl,axis=-1)*self.nl/self.sin
  grad=dt[...,None]*self.et+dl[...,None]*self.el
  return q,grad
 def rhs(self,t,z):
  coef=z.reshape(4,-1);q,der=self.synth(coef,True);h=q[0];u=np.moveaxis(q[1:],0,-1);u=u-np.sum(u*self.p,axis=-1)[...,None]*self.p
  # independent advective momentum: tangent projection of Cartesian directional derivatives; mass flux divergence
  _,fluxgrad=self.synth(self.analysis(np.moveaxis(h[...,None]*u,-1,0)),True)
  dh=-np.einsum('ijkl->jk',fluxgrad*np.eye(3)[:,None,None,:])/S
  adv=np.einsum('ijkd,jkd->jki',der[1:],u)/S
  du=-adv-2*self.mu[...,None]*np.cross(self.p,u)-g*der[0]/S
  du-=np.sum(du*self.p,axis=-1)[...,None]*self.p
  return self.analysis(np.concatenate([dh[None],np.moveaxis(du,-1,0)],axis=0)).ravel()
 def invariants(self,z):
  q,grad=self.synth(z,True);h=q[0];u=np.moveaxis(q[1:],0,-1);curl=np.stack([grad[3,:,:,1]-grad[2,:,:,2],grad[1,:,:,2]-grad[3,:,:,0],grad[2,:,:,0]-grad[1,:,:,1]],axis=-1);vort=np.sum(curl*self.p,axis=-1)+2*S*self.mu
  w=self.w[:,None]*(2*np.pi/self.nl);return np.array([np.sum(w*h),np.sum(w*(.5*h*np.sum(u*u,axis=-1)+.5*g*h*h)),np.sum(w*vort*vort/(2*h))]),float(np.max(abs(np.sum(u*self.p,axis=-1)))),float(h.min())
 def run(self,c,rtol):
  q=initial(self.p,c);z=self.analysis(np.moveaxis(q,-1,0));I0,_,_=self.invariants(z);start=time.process_time()
  sol=solve_ivp(self.rhs,[0,C['horizon']],z.ravel(),rtol=rtol,atol=rtol/10,method='DOP853',max_step=C['reference_max_step'],t_eval=np.linspace(0,C['horizon'],21));assert sol.success,sol.message
  drift=np.zeros(3);rad=0.;mn=1e9
  for v in sol.y.T:
   I,r,m=self.invariants(v.reshape(4,-1));drift=np.maximum(drift,abs(I-I0)/abs(I0));rad=max(rad,r);mn=min(mn,m)
  end=sol.y[:,-1].reshape(4,-1);dq=self.synth(end)-self.synth(z)
  return dict(case=c['name'],L=self.L,rtol=rtol,nfev=sol.nfev,nt=self.nt,nl=self.nl,coefficient_real=end.real.tolist(),coefficient_imag=end.imag.tolist(),mass_relative=float(drift[0]),energy_relative=float(drift[1]),pv_enstrophy_relative=float(drift[2]),radial_velocity_max_m_s=rad,min_depth_m=mn,max_change_height_m=float(abs(dq[0]).max())),time.process_time()-start
 def evaluate(self,coef,p,gradient=False):
  th=np.arccos(np.clip(p[:,2],-1,1));th=np.clip(th,1e-7,np.pi-1e-7) if gradient else th;la=np.arctan2(p[:,1],p[:,0]);st=np.sin(th);st=np.maximum(st,1e-14);et=np.stack([np.cos(th)*np.cos(la),np.cos(th)*np.sin(la),-np.sin(th)],axis=1);el=np.stack([-np.sin(la),np.cos(la),0*la],axis=1)
  q=np.zeros((len(coef),len(p)));dt=q.copy();dl=q.copy()
  for m,k in enumerate(self.slices):
   l=np.arange(m,self.L+1);Y,d=sph_harm_y(l[None,:],m,th[:,None],la[:,None],diff_n=1);fac=1 if m==0 else 2
   q+=fac*(coef[:,k]@Y.T).real
   if gradient:dt+=fac*(coef[:,k]@d[...,0].T).real;dl+=fac*(coef[:,k]@d[...,1].T).real
  if not gradient:return q
  return q,dt[...,None]*et+dl[...,None]/st[None,:,None]*el
if __name__=='__main__':
 name=sys.argv[1];c=next(o for o in C['cases'] if o['name']==name);runs=[];cost=[]
 for L,rtol in [(12,1e-9),(18,1e-9),(24,1e-9),(24,1e-11)]:
  M=Spectral(L);r,t=M.run(c,rtol);runs.append(r);cost.append(dict(L=L,rtol=rtol,cpu_s=t));print(name,L,rtol,r['nfev'],r['mass_relative'],r['energy_relative'],r['pv_enstrophy_relative'],r['radial_velocity_max_m_s'],t,flush=True);(P/f'REF-{name}.json').write_text(json.dumps(runs,indent=2)+'\n');(P/f'REF-COST-{name}.json').write_text(json.dumps(cost,indent=2)+'\n')
