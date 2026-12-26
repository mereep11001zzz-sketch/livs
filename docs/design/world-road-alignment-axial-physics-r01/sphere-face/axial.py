"""WORLD119 candidate: exact shared absolute axial angular momentum flux,
meridional tangent momentum, mass/tracer, explicit RK2. Design only."""
from sphere import *
class AxialMesh(Mesh):
 def __init__(self,level,radius=R):
  super().__init__(level,radius)
  self.coslat=np.sqrt(np.maximum(0,1-self.r[:,2]**2))
  # A/R = (r x p)_z + Omega R cos²(lat) M.
  self.east=unit(np.cross(np.tile([0.,0.,1.],(len(self.r),1)),self.r))
  if np.min(self.coslat)<1e-8: raise ValueError('exact pole-centroid requires special vector cell')
  self.north=np.cross(self.r,self.east)
  self.planetary=OMEGA*radius*self.coslat**2
  self.moment_arm=dot(np.cross(self.edge,self.n),np.tile([0.,0.,1.],(len(self.i),1)))
  theta=self.L/radius
  # Exact integral of r along great-circle segment divided by its length.
  self.arm=self.moment_arm * (2*np.sin(theta/2)/theta)
 def freeze_rotation(self,rot):
  return self.planetary*rot
 def encode(self,U,rot=1):
  a=self.coslat*dot(U[:,1:4],self.east)+self.freeze_rotation(rot)*U[:,0]
  return np.column_stack((U[:,0],dot(U[:,1:4],self.north),U[:,4],a))
 def decode(self,X,rot=1):
  m,pn,q,a=X.T
  pe=(a-self.freeze_rotation(rot)*m)/self.coslat
  return np.column_stack((m,pe[:,None]*self.east+pn[:,None]*self.north,q))
 def flux(self,X,z,rot=1):
  U=self.decode(X,rot);m=U[:,0];v=U[:,1:4]/m[:,None];q=U[:,4]/m;ell=X[:,3]/m
  i,j=self.i,self.j;vi=pt(v[i],self.ri,self.edge);vj=pt(v[j],self.rj,self.edge)
  hi=np.maximum(z[i],z[j]);ml=m[i]*np.exp(-G*(hi-z[i])/C2);mr=m[j]*np.exp(-G*(hi-z[j])/C2)
  ni,nj=dot(vi,self.n),dot(vj,self.n);s=np.maximum(np.abs(ni),np.abs(nj))+C
  fm=.5*(ml*ni+mr*nj-s*(mr-ml)); fq=fm*np.where(fm>=0,q[i],q[j])
  adv=fm[:,None]*np.where((fm>=0)[:,None],vi,vj)
  p=.5*C2*(ml+mr)-.25*s*(ml+mr)*(nj-ni)
  fmi=pt(adv+(p-C2*ml)[:,None]*self.n,self.edge,self.ri)
  fmj=pt(adv+(p-C2*mr)[:,None]*self.n,self.edge,self.rj)
  # Face pressure torque integrated along the great circle. Side-local
  # hydrostatic correction is the terrain torque; on flat terrain its
  # closed cell sum is identically zero. No global correction.
  # Candidate B: reconstruct the absolute specific angular momentum at the
  # face, from parallel-transported tangent velocity and exact local lever;
  # still a single shared conservative flux, no global correction.
  edge_c2=1-self.edge[:,2]**2
  planetary_edge=OMEGA*self.radius*rot*edge_c2
  ell_i=np.cross(self.edge,vi)[:,2]+planetary_edge
  ell_j=np.cross(self.edge,vj)[:,2]+planetary_edge
  af=fm*np.where(fm>=0,ell_i,ell_j)+p*self.arm
  ai=af-C2*ml*self.arm;aj=af-C2*mr*self.arm
  fi=np.column_stack((fm,dot(fmi,self.north[i]),fq,ai))*self.L[:,None]
  fj=np.column_stack((fm,dot(fmj,self.north[j]),fq,aj))*self.L[:,None]
  d=(self.accumulate(j,fj)-self.accumulate(i,fi))*self.inv_area[:,None]
  # Meridional Coriolis only: zonal is already in absolute axial equation.
  d[:,1]+=dot(-self.f[:,None]*rot*np.cross(self.r,U[:,1:4]),self.north)
  outgoing=(np.bincount(i,np.maximum(fm,0)*self.L,len(m))+np.bincount(j,np.maximum(-fm,0)*self.L,len(m)))/(self.area*m)
  torque=float(np.dot(self.L,aj-ai))*self.radius
  return d,outgoing,torque
 def positive(self,X):
  return np.isfinite(X).all() and np.min(X[:,0])>0 and np.min(X[:,2])>=-1e-12 and np.max(X[:,2]-X[:,0])<1e-9
 def astep(self,X,z,dt,rot=1):
  d,o,t=self.flux(X,z,rot)
  if dt*o.max()>.9:raise ValueError('donor CFL exceeds 0.9')
  b=X+dt*d
  if not self.positive(b):raise ValueError('invalid RK Euler stage')
  db,ob,tb=self.flux(b,z,rot)
  if dt*ob.max()>.9:raise ValueError('stage donor CFL exceeds 0.9')
  v=.5*(X+b+dt*db)
  if not self.positive(v):raise ValueError('invalid RK2 state')
  return v,.5*dt*(t+tb)
 def evolve(self,U,z,duration,rot=1,cfl=.35):
  X=self.encode(U,rot);elapsed=0.;steps=0;rejected=0;torque=0.
  while elapsed<duration:
   v=self.decode(X,rot); speed=np.linalg.norm(v[:,1:4],axis=1)/v[:,0]
   dt=min(duration-elapsed,cfl*np.min(self.area/self.perimeter)/(np.max(speed)+C))
   for retry in range(20):
    try: Y,tt=self.astep(X,z,dt,rot);break
    except ValueError: dt*=.5;rejected+=1
   else:raise RuntimeError('step retry exhausted')
   X=Y;torque+=tt;elapsed+=dt;steps+=1
  self.last_ledger={'rejected_steps':rejected,'terrain_torque_integral_kg_m2_s':torque,'absolute_axial_begin':float(self.radius*np.dot(self.area,self.encode(U,rot)[:,3])),'absolute_axial_final':float(self.radius*np.dot(self.area,X[:,3]))}
  return self.decode(X,rot),steps
