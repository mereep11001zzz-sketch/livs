"""WORLD121 two active compressible spherical sheets, ideal-gas energy feedback.
Flat sphere, dry ideal-gas EOS, vapor is passive; vertical exchange parameterized.
Not a hydrostatic primitive-equation atmosphere. Total relative energy shared flux."""
from axial import *
RD=287.05; CP=1004.; CV=CP-RD; GAMMA=CP/CV
class EnergyMesh(AxialMesh):
 def encode_energy(self,m,v,q,T,rot=1):
  U=state(m,v,q); X=self.encode(U,rot); E=m*(CV*T+.5*dot(v,v))
  return np.column_stack((X,E))
 def decode_energy(self,X,rot=1):
  U=self.decode(X[:,:4],rot); m=U[:,0];v=U[:,1:4]/m[:,None];ke=.5*m*dot(v,v);intE=X[:,4]-ke
  return U,v,intE/(CV*m),ke,intE*(GAMMA-1)
 def positive_energy(self,X,rot=1):
  if not self.positive(X[:,:4]):return False
  U,v,T,ke,p=self.decode_energy(X,rot)
  return np.isfinite(T).all() and np.min(T)>0 and np.min(p)>0
 def hflux(self,X,rot=1):
  U,v,T,ke,p=self.decode_energy(X,rot);m=U[:,0];q=U[:,4]/m;E=X[:,4];i,j=self.i,self.j;n=self.n
  vi=pt(v[i],self.ri,self.edge);vj=pt(v[j],self.rj,self.edge);ni=dot(vi,n);nj=dot(vj,n)
  ci=np.sqrt(GAMMA*p[i]/m[i]);cj=np.sqrt(GAMMA*p[j]/m[j]);s=np.maximum(abs(ni)+ci,abs(nj)+cj)
  ml,mr=m[i],m[j]
  fm=.5*(ml*ni+mr*nj-s*(mr-ml));fq=fm*np.where(fm>=0,q[i],q[j])
  up=np.where((fm>=0)[:,None],vi,vj);adv=fm[:,None]*up
  pf=.5*(p[i]+p[j])-.25*s*(ml+mr)*(nj-ni)
  fl=pt(adv+(pf-p[i])[:,None]*n,self.edge,self.ri);fr=pt(adv+(pf-p[j])[:,None]*n,self.edge,self.rj)
  ell=np.cross(self.edge,up)[:,2]+OMEGA*self.radius*rot*(1-self.edge[:,2]**2)
  af=fm*ell+pf*self.arm;ai=af-p[i]*self.arm;aj=af-p[j]*self.arm
  # One shared total energy flux, advective total energy + pressure work.
  # Rusanov dissipation is a conservative numerical flux, not energy loss.
  fe=.5*((E[i]+p[i])*ni+(E[j]+p[j])*nj-s*(E[j]-E[i]))
  fi=np.column_stack((fm,dot(fl,self.north[i]),fq,ai,fe))*self.L[:,None]
  fj=np.column_stack((fm,dot(fr,self.north[j]),fq,aj,fe))*self.L[:,None]
  d=(self.accumulate(j,fj)-self.accumulate(i,fi))*self.inv_area[:,None]
  d[:,1]+=dot(-self.f[:,None]*rot*np.cross(self.r,U[:,1:4]),self.north)
  out=(np.bincount(i,np.maximum(fm,0)*self.L,len(m))+np.bincount(j,np.maximum(-fm,0)*self.L,len(m)))/(self.area*m)
  return d,out
 def total(self,X):
  return np.sum(X*self.area[None,:,None],axis=(0,1))*np.array([1.,1.,1.,self.radius,1.])
 def mixing(self,X,dt,tau,rot=1):
  if not np.isfinite(tau): return X.copy(),0.
  if tau<=0:raise ValueError('positive mixing time')
  Y=X.copy();m0,m1=X[:,:,0];mu=m0*m1/(m0+m1);a=np.exp(-dt/tau);dm=mu*(1-a)
  J=dm[:,None]*(X[1]/m1[:,None]-X[0]/m0[:,None]);Y[0]+=J;Y[1]-=J
  v0=self.decode_energy(X[0],rot)[1];v1=self.decode_energy(X[1],rot)[1]
  heat=.5*mu*(1-a*a)*dot(v0-v1,v0-v1)
  if not all(self.positive_energy(x,rot) for x in Y):raise ValueError('invalid mixing')
  return Y,float(np.dot(self.area,heat))
 def step(self,X,dt,mix_tau,rot,heat):
  A,h1=self.mixing(X,dt/2,mix_tau,rot); D=[];B=[]
  for l,x in enumerate(A):
   d,o=self.hflux(x,rot);d[:,4]+=heat[l]
   if dt*o.max()>.9:raise ValueError('outflow')
   b=x+dt*d
   if not self.positive_energy(b,rot):raise ValueError('Euler stage positivity')
   D.append(d);B.append(b)
  Cc=[]
  for l,b in enumerate(B):
   d,o=self.hflux(b,rot);d[:,4]+=heat[l]
   if dt*o.max()>.9:raise ValueError('stage outflow')
   c=.5*(A[l]+b+dt*d)
   if not self.positive_energy(c,rot):raise ValueError('RK2 positivity')
   Cc.append(c)
  Y,h2=self.mixing(np.array(Cc),dt/2,mix_tau,rot)
  return Y,h1+h2
 def evolve(self,X,duration,mix_tau=np.inf,rot=1,heat=None,cfl=.25):
  heat=np.zeros((2,len(self.r))) if heat is None else np.broadcast_to(heat,(2,len(self.r))).copy()
  dt_heat=float(np.sum(heat*self.area[None])); t=0.;steps=0;rejected=0;mix_heat=0.
  while t<duration:
   speed=[]
   for x in X:
    U,v,T,ke,p=self.decode_energy(x,rot);speed.append(np.max(np.linalg.norm(v,axis=1)+np.sqrt(GAMMA*p/U[:,0])))
   dt=min(duration-t,cfl*np.min(self.area/self.perimeter)/max(speed))
   for _ in range(24):
    try:Y,h=self.step(X,dt,mix_tau,rot,heat);break
    except ValueError:dt*=.5;rejected+=1
   else:raise RuntimeError('step retries exhausted')
   t+=dt;X=Y;steps+=1;mix_heat+=h
  self.last={'steps':steps,'rejected':rejected,'external_heat_J':dt_heat*duration,'vertical_kinetic_to_internal_expected_J':mix_heat}
  return X
