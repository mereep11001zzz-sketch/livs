"""WORLD120 two active isothermal layers with shared barotropic pressure.
Design-only reduced model, not hydrostatic primitive equations or full energy."""
from axial import *
class LayerMesh(AxialMesh):
 def encode_layers(self,U,rot=1):return np.stack([self.encode(v,rot) for v in U])
 def decode_layers(self,X,rot=1):return np.stack([self.decode(v,rot) for v in X])
 def layers_positive(self,X):return all(self.positive(x) for x in X)
 def hflux(self,X,z,rot=1):
  U=self.decode_layers(X,rot); ms=U[:,:,0]; total=ms.sum(0); v=U[:,:,1:4]/ms[:,:,None]; q=X[:,:,2]/ms
  i,j=self.i,self.j; L=self.L; n=self.n
  vi=np.stack([pt(a[i],self.ri,self.edge) for a in v]); vj=np.stack([pt(a[j],self.rj,self.edge) for a in v])
  ni=np.sum(vi*n[None],axis=2);nj=np.sum(vj*n[None],axis=2);s=np.maximum(np.abs(ni).max(0),np.abs(nj).max(0))+C
  hi=np.maximum(z[i],z[j]); ml=ms[:,i]*np.exp(-G*(hi-z[i])/C2); mr=ms[:,j]*np.exp(-G*(hi-z[j])/C2)
  ML=ml.sum(0);MR=mr.sum(0)
  fm=.5*(ml*ni+mr*nj-s[None]*(mr-ml))
  self.last_face_mass_flux=fm.copy()  # diagnostic, kg/(m s), along i→j
  # shared integrated barotropic acoustic pressure; per-side fraction partitions
  # forces between layers, not a resolved baroclinic pressure-interface slope.
  p=.5*C2*(ML+MR)-.25*s*np.sum((ml+mr)*(nj-ni),axis=0)
  edgeplanet=OMEGA*self.radius*rot*(1-self.edge[:,2]**2)
  res=[];out=[];tau=[]
  for k in range(len(X)):
   wkL=ml[k]/ML;wkR=mr[k]/MR
   f=fm[k];fq=f*np.where(f>=0,q[k,i],q[k,j])
   up=np.where((f>=0)[:,None],vi[k],vj[k]);adv=f[:,None]*up
   pl=wkL*(p-C2*ML);pr=wkR*(p-C2*MR)
   momL=pt(adv+pl[:,None]*n,self.edge,self.ri);momR=pt(adv+pr[:,None]*n,self.edge,self.rj)
   ell=np.cross(self.edge,up)[:,2]+edgeplanet
   axial=f*ell;ai=axial+pl*self.arm;aj=axial+pr*self.arm
   fi=np.column_stack((f,dot(momL,self.north[i]),fq,ai))*L[:,None]
   fj=np.column_stack((f,dot(momR,self.north[j]),fq,aj))*L[:,None]
   d=(self.accumulate(j,fj)-self.accumulate(i,fi))*self.inv_area[:,None]
   d[:,1]+=dot(-self.f[:,None]*rot*np.cross(self.r,U[k,:,1:4]),self.north)
   outgoing=(np.bincount(i,np.maximum(f,0)*L,len(total))+np.bincount(j,np.maximum(-f,0)*L,len(total)))/(self.area*ms[k])
   res.append(d);out.append(outgoing);tau.append(float(np.dot(L,aj-ai))*self.radius)
  return np.array(res),np.array(out),np.array(tau)
 def ke(self,X,rot=1):
  U=self.decode_layers(X,rot)
  return float(np.sum(.5*np.sum(U[:,:,1:4]**2,axis=2)/U[:,:,0]*self.area[None]))
 def vertical(self,X,dt,mix_tau,relax_tau,rot=1,fraction=.65):
  # Two directed conservative transfers. First relax layer mass toward fixed
  # reference fraction, then exchange equal amounts both ways (shear mixing).
  # Both are parameterized exchange, not diagnosed vertical velocity.
  Y=X.copy(); before=self.ke(Y,rot); M=Y[:,:,0].sum(0); V=self.decode_layers(Y,rot); dv2=np.sum((V[0,:,1:4]/V[0,:,0,None]-V[1,:,1:4]/V[1,:,0,None])**2,axis=1)
  amount=(Y[0,:,0]-fraction*M)*(-np.expm1(-dt/relax_tau)) if np.isfinite(relax_tau) else np.zeros_like(M)
  out0=np.maximum(amount,0);out1=np.maximum(-amount,0)
  J0=out0[:,None]*Y[0]/Y[0,:,0,None];J1=out1[:,None]*Y[1]/Y[1,:,0,None]
  delta=J1-J0
  loss=.5*(Y[1,:,0]*out0/(Y[1,:,0]+out0)+Y[0,:,0]*out1/(Y[0,:,0]+out1))*dv2
  Y[0]+=delta;Y[1]-=delta; vd=delta.copy()
  if np.isfinite(mix_tau):
   m0,m1=Y[:,:,0]; transfer=(m0*m1/(m0+m1))*(-np.expm1(-dt/mix_tau))
   V=self.decode_layers(Y,rot); dv2=np.sum((V[0,:,1:4]/m0[:,None]-V[1,:,1:4]/m1[:,None])**2,axis=1)
   mu=m0*m1/(m0+m1); a=1-transfer/mu
   loss+=.5*mu*(1-a*a)*dv2
   J=transfer[:,None]*(Y[1]/m1[:,None]-Y[0]/m0[:,None]);Y[0]+=J;Y[1]-=J;vd+=J
  assert self.layers_positive(Y)
  after=self.ke(Y,rot)
  removed=float(np.dot(self.area,loss))
  ledger=np.dot(self.area,vd)*np.array([1,1,1,self.radius])
  return Y,{'kinetic_removed_J':removed,'ke_check_rel':abs((before-after)-removed)/max(1,before),'transfer_into_layer0':ledger.tolist(),'column_residual':float(np.max(np.abs(Y.sum(0)-X.sum(0))/np.maximum(1,np.abs(X).sum(0))))}
 def step2(self,X,z,dt,mix_tau,relax_tau,rot=1):
  A,v1=self.vertical(X,dt/2,mix_tau,relax_tau,rot)
  d,o,t=self.hflux(A,z,rot)
  if dt*o.max()>.9:raise ValueError('donor CFL')
  B=A+dt*d
  if not self.layers_positive(B):raise ValueError('Euler stage')
  db,ob,tb=self.hflux(B,z,rot)
  if dt*ob.max()>.9:raise ValueError('stage donor CFL')
  Cc=.5*(A+B+dt*db)
  if not self.layers_positive(Cc):raise ValueError('RK2')
  E,v2=self.vertical(Cc,dt/2,mix_tau,relax_tau,rot)
  return E,.5*dt*(t+tb),v1['kinetic_removed_J']+v2['kinetic_removed_J'],max(v1['column_residual'],v2['column_residual']),np.array(v1['transfer_into_layer0'])+np.array(v2['transfer_into_layer0']),max(v1['ke_check_rel'],v2['ke_check_rel'])
 def evolve2(self,U,z,duration,mix_tau=np.inf,relax_tau=np.inf,rot=1,cfl=.35):
  X=self.encode_layers(U,rot);t=0;steps=0;retrycount=0;torque=np.zeros(2);removed=0.;res=0.;vertical=np.zeros(4);keres=0.
  while t<duration:
   V=self.decode_layers(X,rot);speed=np.linalg.norm(V[:,:,1:4],axis=2)/V[:,:,0]
   dt=min(duration-t,cfl*np.min(self.area/self.perimeter)/(speed.max()+C))
   for _ in range(20):
    try:Y,tt,rr,dd,vv,kk=self.step2(X,z,dt,mix_tau,relax_tau,rot);break
    except ValueError:dt*=.5;retrycount+=1
   else:raise RuntimeError('retry exhausted')
   X=Y;t+=dt;steps+=1;torque+=tt;removed+=rr;res=max(res,dd);vertical+=vv;keres=max(keres,kk)
  self.last={'steps':steps,'rejected_steps':retrycount,'torque_integral_by_layer':torque.tolist(),'vertical_kinetic_removed_J':removed,'max_vertical_column_residual':res,'vertical_transfer_into_layer0':vertical.tolist(),'max_kinetic_ledger_rel_residual':keres}
  return self.decode_layers(X,rot)
 def budget(self,U,rot=1):
  X=self.encode_layers(U,rot)
  return np.stack([np.dot(self.area,x) for x in X]) * np.array([1,1,1,self.radius])
 def pressure_interfaces(self,U):
  # 2 mass layers bottom→top, zero top pressure diagnostic (not EOS vertical solution).
  return G*np.stack([U[:,:,0].sum(0),U[1,:,0],np.zeros(len(self.r))])
