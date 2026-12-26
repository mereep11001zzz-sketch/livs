"""Two fixed-height dry gas slabs on a spherical thin shell with
gravity-aware vertical pressure equilibration and instability exchange.
Not solved vertical momentum or continuous hydrostatic primitive equations.
"""
from energy import *
DZ=1000.; Z=np.array([500.,1500.]); G0=9.80665
class AtmosMesh(EnergyMesh):
 def encode_column(self,M,v,q,T,rot=1,g=G0):
  X=np.stack([self.encode_energy(M[k],v[k],q[k],T[k],rot) for k in range(2)])
  X[:,:,4]+=g*Z[:,None]*M
  return X
 def slab(self,X,k,rot,g):
  Y=X[k].copy();Y[:,4]-=g*Z[k]*Y[:,0]
  U,v,T,ke,p=self.decode_energy(Y,rot)
  return U,v,T,ke,p
 def field(self,X,rot,g):
  s=[self.slab(X,k,rot,g) for k in range(2)]
  return tuple(np.stack([x[i] for x in s]) for i in range(5))
 def valid_col(self,X,rot,g):
  return all(self.positive_energy(self.strip(X,k,g),rot) for k in range(2))
 def strip(self,X,k,g):
  Y=X[k].copy();Y[:,4]-=g*Z[k]*Y[:,0];return Y
 def h_rhs(self,X,k,rot,g):
  d,o=self.hflux(self.strip(X,k,g),rot);d[:,4]+=g*Z[k]*d[:,0];return d,o
 def pressure_interface(self,X,rot,g):
  U,v,T,ke,p=self.field(X,rot,g)
  # Piecewise-isothermal center-to-interface hydrostatic extrapolation,
  # from approximate slab mean density p_center=P_integrated/DZ.
  pf=np.stack([p[0]/DZ*np.exp(-g*DZ/(2*RD*T[0])),p[1]/DZ*np.exp(g*DZ/(2*RD*T[1]))])
  return pf,T,p
 def ref_mass(self,T,total,g=G0):
  ratio=T[0]/T[1]*np.exp(-g*DZ/(2*RD)*(1/T[0]+1/T[1]))
  return np.stack([total/(1+ratio),total*ratio/(1+ratio)])
 def vertical(self,X,dt,rot,g,tau_pressure=1800.,tau_mix=900.):
  Y=X.copy();pf,T,P=self.pressure_interface(Y,rot,g);M=Y[:,:,0];mu=M[0]*M[1]/M.sum(0)
  # signed interlayer mass flux from hydrostatic interface pressure imbalance.
  # Overpressure below -> upward; unlike a resolved velocity this is a relaxation law.
  dm=mu*(-np.expm1(-dt/tau_pressure))*np.tanh(np.log(pf[0]/pf[1])) if np.isfinite(tau_pressure) else np.zeros_like(mu)
  # pressure work included via donor enthalpy E/M+P/M.
  specific=Y/M[:,:,None];specific[:,:,4]+=P/M
  delta=np.maximum(dm,0)[:,None]*specific[0]-np.maximum(-dm,0)[:,None]*specific[1]
  Y[0]-=delta;Y[1]+=delta
  if not self.valid_col(Y,rot,g):raise ValueError('invalid pressure relaxation stage')
  # instability closure: dry static energy (cp*T+gz) lower > upper means
  # superadiabatic lapse rate. Exchange same mass in both directions.
  pf,T,P=self.pressure_interface(Y,rot,g);M=Y[:,:,0];mu=M[0]*M[1]/M.sum(0)
  unstable=np.maximum(0,(CP*(T[0]-T[1])-g*DZ)/(CP*20.))
  mix=.5*mu*(-np.expm1(-dt/tau_mix))*np.minimum(1,unstable) if np.isfinite(tau_mix) else np.zeros_like(mu)
  specific=Y/M[:,:,None];specific[:,:,4]+=P/M
  d2=mix[:,None]*(specific[0]-specific[1]);Y[0]-=d2;Y[1]+=d2
  if not self.valid_col(Y,rot,g):raise ValueError('invalid convection stage')
  metric={'upward_pressure_mass':float(np.dot(self.area,np.maximum(dm,0))),'downward_pressure_mass':float(np.dot(self.area,np.maximum(-dm,0))),'symmetric_convective_mass':float(np.dot(self.area,mix)),'vertical_upward_extensive':(np.dot(self.area,delta+d2)*np.array([1.,1.,1.,self.radius,1.])).tolist(),'column_residual':float(np.max(np.abs(Y.sum(0)-X.sum(0))/np.maximum(1,np.abs(X).sum(0))))}
  return Y,metric
 def step_col(self,X,dt,rot,g,tp,tm):
  A,l1=self.vertical(X,dt/2,rot,g,tp,tm);d=[];B=[]
  for k in range(2):
   dk,o=self.h_rhs(A,k,rot,g)
   if dt*o.max()>.9:raise ValueError('outgoing mass stage')
   d.append(dk);B.append(A[k]+dt*dk)
  B=np.array(B)
  if not self.valid_col(B,rot,g):raise ValueError('RK1')
  C=[]
  for k in range(2):
   dk,o=self.h_rhs(B,k,rot,g)
   if dt*o.max()>.9:raise ValueError('outgoing mass stage')
   C.append(.5*(A[k]+B[k]+dt*dk))
  C=np.array(C)
  if not self.valid_col(C,rot,g):raise ValueError('RK2')
  Y,l2=self.vertical(C,dt/2,rot,g,tp,tm)
  return Y,l1,l2
 def evolve_col(self,X,duration,rot=1,g=G0,tp=1800.,tm=900.,cfl=.25):
  t=0.;steps=0;rejected=0;ledger={'upward_pressure_mass':0.,'downward_pressure_mass':0.,'symmetric_convective_mass':0.,'vertical_upward_extensive':np.zeros(5),'column_residual':0.}
  while t<duration:
   U,v,T,ke,p=self.field(X,rot,g);speed=np.max(np.linalg.norm(v,axis=2)+np.sqrt(GAMMA*RD*T))
   dt=min(duration-t,cfl*np.min(self.area/self.perimeter)/speed)
   for _ in range(24):
    try:Y,a,b=self.step_col(X,dt,rot,g,tp,tm);break
    except ValueError:dt*=.5;rejected+=1
   else:raise RuntimeError('step retry exhausted')
   X=Y;t+=dt;steps+=1
   for l in (a,b):
    for key in ('upward_pressure_mass','downward_pressure_mass','symmetric_convective_mass'):ledger[key]+=l[key]
    ledger['vertical_upward_extensive']+=l['vertical_upward_extensive'];ledger['column_residual']=max(ledger['column_residual'],l['column_residual'])
  ledger['vertical_upward_extensive']=ledger['vertical_upward_extensive'].tolist();ledger.update(steps=steps,rejected=rejected)
  return X,ledger
 def budget_layer(self,X):return np.stack([np.dot(self.area,x) for x in X])*np.array([1,1,1,self.radius,1])
