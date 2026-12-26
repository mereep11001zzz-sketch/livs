"""Thermal reduced-gravity shallow-water sheet on a flat sphere.
Conservative mechanical energy; P=ρ0 b h²/2, b from E−KE.
No hydrostatic multilayer interfaces, dry-gas EOS, terrain or full climate.
"""
from axial import *
RHO=1.0; H0=5000.; B0=.10; TREF=300.; GRAV=9.80665
class HydroMesh(AxialMesh):
 def encode_h(self,h,v,b,rot=1):
  h=np.broadcast_to(h,(len(self.r),));b=np.broadcast_to(b,h.shape);M=RHO*h
  u=state(M,v,np.zeros(len(h)));x=self.encode(u,rot)
  E=.5*M*dot(v,v)+.5*RHO*b*h*h
  return np.column_stack((x,E))
 def fields(self,X,rot=1):
  U=self.decode(X[:,:4],rot);M=U[:,0];v=U[:,1:4]/M[:,None];h=M/RHO;ke=.5*M*dot(v,v);P=X[:,4]-ke
  b=2*P/(RHO*h*h)
  return h,v,b,P,ke
 def valid(self,X,rot,gravity):
  if not self.positive(X[:,:4]) or not np.isfinite(X).all():return False
  h,v,b,P,ke=self.fields(X,rot)
  return bool(np.isfinite(b).all() and (P.min()>0 if gravity else P.min()>=-1e-10))
 def rhs_h(self,X,rot=1,gravity=True):
  h,v,b,P,ke=self.fields(X,rot);M=X[:,0];E=X[:,4];i,j=self.i,self.j
  if not gravity:P=np.zeros_like(P);b=np.zeros_like(b)
  vi=pt(v[i],self.ri,self.edge);vj=pt(v[j],self.rj,self.edge);ni=dot(vi,self.n);nj=dot(vj,self.n)
  # gravity-wave signal speed c=sqrt(b h), thermal buoyancy b carried implicitly in smooth solution.
  s=np.maximum(abs(ni)+np.sqrt(b[i]*h[i]),abs(nj)+np.sqrt(b[j]*h[j]))
  ml,mr=M[i],M[j]
  fm=.5*(ml*ni+mr*nj-s*(mr-ml));up=np.where((fm>=0)[:,None],vi,vj)
  adv=fm[:,None]*up;pf=.5*(P[i]+P[j])-.25*s*(ml+mr)*(nj-ni)
  fl=pt(adv+(pf-P[i])[:,None]*self.n,self.edge,self.ri)
  fr=pt(adv+(pf-P[j])[:,None]*self.n,self.edge,self.rj)
  ell=np.cross(self.edge,up)[:,2]+OMEGA*self.radius*rot*(1-self.edge[:,2]**2)
  A=fm*ell+pf*self.arm;ai=A-P[i]*self.arm;aj=A-P[j]*self.arm
  fe=.5*((E[i]+P[i])*ni+(E[j]+P[j])*nj-s*(E[j]-E[i]))
  fi=np.column_stack((fm,dot(fl,self.north[i]),np.zeros_like(fm),ai,fe))*self.L[:,None]
  fj=np.column_stack((fm,dot(fr,self.north[j]),np.zeros_like(fm),aj,fe))*self.L[:,None]
  d=(self.accumulate(j,fj)-self.accumulate(i,fi))*self.inv_area[:,None]
  d[:,1]+=dot(-self.f[:,None]*rot*np.cross(self.r,v*M[:,None]),self.north)
  outgoing=(np.bincount(i,np.maximum(fm,0)*self.L,len(h))+np.bincount(j,np.maximum(-fm,0)*self.L,len(h)))/(self.area*M)
  return d,outgoing
 def step_h(self,X,dt,rot,gravity):
  d,o=self.rhs_h(X,rot,gravity);B=X+dt*d
  if dt*o.max()>.9 or not self.valid(B,rot,gravity):raise ValueError('invalid RK1')
  db,ob=self.rhs_h(B,rot,gravity);Y=.5*(X+B+dt*db)
  if dt*ob.max()>.9 or not self.valid(Y,rot,gravity):raise ValueError('invalid RK2')
  return Y
 def advance(self,X,duration,rot=1,gravity=True,cfl=.25):
  t=0.;steps=0;reject=0
  while t<duration:
   h,v,b,P,k=self.fields(X,rot);signal=np.max(np.linalg.norm(v,axis=1)+(np.sqrt(np.maximum(0,b*h)) if gravity else 0))
   dt=min(duration-t,cfl*np.min(self.area/self.perimeter)/signal) if signal>0 else duration-t
   for _ in range(24):
    try:Y=self.step_h(X,dt,rot,gravity);break
    except ValueError:dt*=.5;reject+=1
   else:raise RuntimeError('retry exhausted')
   X=Y;t+=dt;steps+=1
  return X,steps,reject
 def budget_h(self,X):
  z=np.dot(self.area,X);z[3]*=self.radius;return z
