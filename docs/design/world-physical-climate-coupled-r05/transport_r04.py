"""R04 reduced conservative total-energy layer + linear staggered free surface.
The dry layer is the momentum carrier; vapour is an active-pressure tracer.
"""
import numpy as np
from scipy.sparse import coo_matrix, diags, bmat, eye
from scipy.sparse.linalg import splu
from transport_r03 import Transport as Previous, diff, R,G,M0,RD,RHO,CP,CI,LF,C0
LV=2.5e6; RV=461.
class Transport(Previous):
 def __init__(self,g,enabled=True):
    super().__init__(g,enabled)
    self.eta=np.zeros_like(self.m); self.fxv=np.zeros_like(self.m);self.fyv=np.zeros_like(self.m)
    # bathymetric depth of real wet raster, not the tracer mixed-layer thickness
    self.depth=np.where(self.wet,g.depth,0.)
    self.hx=self.wetx*np.minimum(self.depth,np.roll(self.depth,-1,1))
    self.hy=self.wety*np.minimum(self.depth,np.roll(self.depth,-1,0))
    self.dx=g.ewlen[:,None];self.dy=self.southdist
    self.max_stress_impulse_error=0.;self.max_wave_energy_error=0.;self.max_total_energy_error=0.;self.max_eta_volume_error=0.
    self.max_air_energy_error=0.;self.max_salt_error=0.
    self._setup_wave()
 def _setup_wave(self):
    H,W=self.m.shape; ids=np.arange(H*W).reshape(H,W);self.wi=ids[self.wet];self.xi=ids[self.hx>0];self.yi=ids[self.hy>0]
    self._n=len(self.wi);self._nx=len(self.xi);self._ny=len(self.yi)
    index=np.full(H*W,-1);index[self.wi]=np.arange(self._n)
    xi2=np.roll(ids,-1,1).ravel()[self.xi];yi2=np.roll(ids,-1,0).ravel()[self.yi]
    first=np.r_[self.xi,self.yi];second=np.r_[xi2,yi2];self._first=first;self._second=second
    nface=len(first);j=np.arange(nface)
    metric=np.r_[np.broadcast_to(self.e,(H,W)).ravel()[self.xi],np.broadcast_to(self.n,(H,W)).ravel()[self.yi]]
    h=np.r_[self.hx.ravel()[self.xi],self.hy.ravel()[self.yi]]
    dist=np.r_[np.broadcast_to(self.dx,(H,W)).ravel()[self.xi],np.broadcast_to(self.dy,(H,W)).ravel()[self.yi]]
    self._fm=RHO*h*dist*metric;self._cm=RHO*G*self.wfrac.ravel()[self.wi]
    # z = sqrt(energy weight)*physical state. Discrete wave matrix is skew.
    c=G/dist*np.sqrt(self._fm)
    D=coo_matrix((np.r_[c/np.sqrt(self._cm[index[first]]),-c/np.sqrt(self._cm[index[second]])],(np.r_[j,j],np.r_[index[first],index[second]])),shape=(nface,self._n)).tocsc()
    # Coriolis coupling between perpendicular faces meeting at a common wet cell,
    # weighted-coordinate skew pairs; coast staggering is a deliberate approximation.
    rows=[];cols=[];data=[]
    xidx={int(i):j for j,i in enumerate(self.xi)};yidx={int(i):self._nx+j for j,i in enumerate(self.yi)}
    for ident in self.wi:
      i=int(ident);r,c0=divmod(i,W);xs=[xidx.get(i),xidx.get(r*W+(c0-1)%W)];ys=[yidx.get(i),yidx.get(i-W) if r else None]
      for a in xs:
       for b in ys:
        if a is not None and b is not None:
         val=float(gf:=self.g.f[r,0])/4
         rows.extend([a,b]);cols.extend([b,a]);data.extend([-val,val])
    C=coo_matrix((data,(rows,cols)),shape=(nface,nface)).tocsc()
    self._wave=bmat([[None,-D.T],[D,C]],format='csc');self._lu={}
 def mechanical(self):
    air=.5*self.m*(self.u**2+self.v**2)
    oc=.5*RHO*G*self.wfrac*self.eta**2+.5*RHO*(self.hx*np.broadcast_to(self.dx*self.e,self.m.shape)*self.fxv**2+self.hy*np.broadcast_to(self.dy*self.n,self.m.shape)*self.fyv**2)
    return float(np.mean(air+oc))
 def air_step(self,A,q,dt):
    m,u,v=self.m,self.u,self.v;T=A/(C0*m/M0);p=(RD*m+RV*q)*(T+273.15);c=np.sqrt(1.32*RD*np.maximum(T+273.15,100))
    vs=-v;ax=np.maximum(abs(u)+c,np.roll(abs(u)+c,-1,1));ay=np.maximum(abs(vs)+c,np.roll(abs(vs)+c,-1,0))
    fx=.5*(m*u+np.roll(m*u,-1,1)-ax*(np.roll(m,-1,1)-m))*self.e*dt
    fy=.5*(m*vs+np.roll(m*vs,-1,0)-ay*(np.roll(m,-1,0)-m))*self.n*dt;fy[-1]=0
    def adv(a):
      x=a/m;return a+diff(fx*np.where(fx>=0,x,np.roll(x,-1,1)),fy*np.where(fy>=0,x,np.roll(x,-1,0)))
    en=A+LV*q+.5*m*(u*u+v*v);old=float(en.mean())
    ppX=.5*(p+np.roll(p,-1,1));ppY=.5*(p+np.roll(p,-1,0))
    # pressure work is a shared physical flux; absolute pressure times normal face velocity
    workx=ppX*.5*(u+np.roll(u,-1,1))*self.e*dt;worky=ppY*.5*(vs+np.roll(vs,-1,0))*self.n*dt;worky[-1]=0
    # symmetric local pressure differences (constant pressure gives exact rest)
    px,py=self.gradient(p);mm=m+diff(fx,fy);qq=adv(q);mx=adv(m*u)-dt*px;my=adv(m*v)-dt*py
    E=adv(en)+diff(workx,worky)
    if mm.min()<=0 or qq.min()<-1e-10:raise FloatingPointError('air positivity')
    u1=mx/mm;v1=my/mm;theta=(self.g.f+u1*np.tan(self.g.lat[:,None])/R)*dt
    damp=np.exp(-dt/18000.);self.u=damp*(u1*np.cos(theta)+v1*np.sin(theta));self.v=damp*(v1*np.cos(theta)-u1*np.sin(theta));self.m=mm
    newA=E-LV*qq-.5*mm*(self.u**2+self.v**2)
    self.max_air_energy_error=max(self.max_air_energy_error,abs(float(np.mean(newA+LV*qq+.5*mm*(self.u**2+self.v**2)))-old))
    cfl=float(np.max((abs(u)+c)*self.e*dt+(abs(v)+c)*(self.n+np.vstack([np.zeros_like(self.n[:1]),self.n[:-1]]))*dt/2));self.max_cfl=max(self.max_cfl,cfl)
    if cfl>.78:raise FloatingPointError(f'air CFL {cfl}')
    self.min_air_mass=min(self.min_air_mass,float(mm.min()));self.max_dry_error=max(self.max_dry_error,abs(float(mm.sum())-self.dry0)/mm.size)
    self.max_air_speed=max(self.max_air_speed,float(np.max(np.hypot(self.u,self.v))))
    if np.min(newA/(C0*mm/M0)+273.15)<=100:raise FloatingPointError('air temperature outside closure')
    return newA,qq
 def ocean_step(self,E,M,S,dt,phase):
    # face-centred pair stress; exact opposing increments to each participating air column.
    u=self.u.ravel();v=self.v.ravel();m=self.m.ravel();heat=np.zeros_like(u)
    ov=np.r_[self.fxv.ravel()[self.xi],self.fyv.ravel()[self.yi]]
    # two disjoint neighbour phases per axis; vectorized accumulation requires sequential individual overlaps handled by split parity
    for axis,(a0,b0,neg) in enumerate([(0,self._nx,1),(self._nx,len(ov),-1)]):
      air=u if axis==0 else v
      for endpoint in [self._first,self._second]:
       ids=endpoint[a0:b0];mo=self._fm[a0:b0];ma=m[ids];va=air[ids]*neg;vo=ov[a0:b0]
       k=.5*.0013*1.2*np.abs(va-vo)*np.r_[self.wetx.ravel()[self.xi],self.wety.ravel()[self.yi]][a0:b0]
       imp=ma*mo/(ma+mo)*(-np.expm1(-k*(1/ma+1/mo)*dt))*(va-vo)
       na=va-imp/ma;no=vo+imp/mo
       heat[ids]+=.5*(ma*(va*va-na*na)+mo*(vo*vo-no*no))
       self.max_stress_impulse_error=max(self.max_stress_impulse_error,float(np.max(np.abs(ma*(na-va)+mo*(no-vo)),initial=0)))
       air[ids]=na*neg;ov[a0:b0]=no
    ec=self.eta.ravel()[self.wi];x=np.r_[ec*np.sqrt(self._cm),ov*np.sqrt(self._fm)]
    e0=np.dot(x,x);n=len(x)
    if dt not in self._lu:
      I=eye(n,format='csc');self._lu[dt]=(splu(I-.5*dt*self._wave),I+.5*dt*self._wave)
    lu,MAT=self._lu[dt];x=lu.solve(MAT@x);e1=np.dot(x,x)
    self.max_wave_energy_error=max(self.max_wave_energy_error,abs(e1-e0)/max(1.,e0))
    self.eta.ravel()[self.wi]=x[:self._n]/np.sqrt(self._cm)
    self.max_eta_volume_error=max(self.max_eta_volume_error,abs(float(np.mean(self.eta*self.wfrac))))
    ov=x[self._n:]/np.sqrt(self._fm);damp=np.exp(-dt/43200.);loss=.5*self._fm*ov*ov*(1-damp*damp);ov*=damp
    # return dissipated sea momentum energy to liquid/ice enthalpy of neighboring sea cells
    np.add.at(E.ravel(),self._first,loss*.5);np.add.at(E.ravel(),self._second,loss*.5)
    self.fxv.ravel()[self.xi]=ov[:self._nx];self.fyv.ravel()[self.yi]=ov[self._nx:]
    self.ou=.5*(self.fxv+np.roll(self.fxv,1,1));self.ov=-.5*(self.fyv+np.vstack([np.zeros_like(self.fyv[:1]),self.fyv[:-1]]))
    self.max_height=max(self.max_height,float(np.max(abs(self.eta))));self.max_current=max(self.max_current,float(np.max(np.hypot(self.ou,self.ov))))
    T,I,L,sal=phase(E,M,S);s=self.wfrac
    def flux(m):
      conc=np.divide(m,s,out=np.zeros_like(m),where=self.wet);x=self.fxv;y=self.fyv
      fx=x*self.e*dt*self.wetx*np.where(x>=0,conc,np.roll(conc,-1,1));fy=y*self.n*dt*self.wety*np.where(y>=0,conc,np.roll(conc,-1,0));fy[-1]=0
      outgoing=np.maximum(fx,0)+np.maximum(-np.roll(fx,1,1),0)+np.maximum(fy,0)+np.vstack([np.zeros_like(fy[:1]),np.maximum(-fy[:-1],0)])
      if np.any(outgoing>.9*m+1e-9):raise FloatingPointError('ocean tracer CFL')
      return fx,fy
    def trans(a,fx,fy):return diff(fx*np.where(fx>=0,a,np.roll(a,-1,1)),fy*np.where(fy>=0,a,np.roll(a,-1,0)))
    fx,fy=flux(np.where(self.wet,L,0));ix,iy=flux(np.where(self.wet,I,0))
    mi=diff(ix,iy);ml=diff(fx,fy);trS=trans(np.divide(S,L,out=np.zeros_like(S),where=L>1e-20),fx,fy)
    trE=trans(CP*T,fx,fy)+trans(CI*T-LF,ix,iy)
    self.max_ice_error=max(self.max_ice_error,abs(float(mi.mean())))
    return E+trE,M+mi+ml,S+trS,heat.reshape(self.m.shape)
 def step(self,A,q,E,M,S,seconds,phase,dtmax):
    if not self.enabled:return A,q,E,M,S
    old=(float(A.mean()+E.mean()+LV*q.mean())+self.mechanical(),float(q.mean()+M.mean()),float(S.mean()))
    n=int(np.ceil(seconds/dtmax));dt=seconds/n
    for _ in range(n):
      A,q=self.air_step(A,q,dt);E,M,S,h=self.ocean_step(E,M,S,dt,phase);A+=h
      if not np.all(np.isfinite(E)) or min(M.min(),S.min(),q.min())<-1e-8:raise FloatingPointError('coupled nonfinite/negative mass')
    self.max_total_energy_error=max(self.max_total_energy_error,abs(float(A.mean()+E.mean()+LV*q.mean())+self.mechanical()-old[0]))
    self.max_water_error=max(self.max_water_error,abs(float(q.mean()+M.mean())-old[1]));self.max_salt_error=max(self.max_salt_error,abs(float(S.mean())-old[2]))
    return A,q,E,M,S
