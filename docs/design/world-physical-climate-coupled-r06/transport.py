"""R05 reduced separated surface/deep/ice face velocities, R04 air and free surface.
Fixed reference upper inertia partitioned according to adjacent phase fractions.
Pair impulse and thermal ledger exact within the reduction; not nonlinear GCM.
"""
import numpy as np
from transport_r04 import Transport as R04,diff,R,G,M0,RD,RHO,CP,CI,LF,C0,LV
def pair(va,vb,ma,mb,k,dt):
    """Exact frozen-coefficient dissipative exchange. Zero masses are inactive."""
    active=(ma>0)&(mb>0)&(k>0)
    red=np.divide(ma*mb,ma+mb,out=np.zeros_like(va),where=active)
    rate=np.divide(k,red,out=np.zeros_like(va),where=active)
    impulse=red*(-np.expm1(-dt*rate))*(va-vb)
    na=va-np.divide(impulse,ma,out=np.zeros_like(va),where=ma>0)
    nb=vb+np.divide(impulse,mb,out=np.zeros_like(vb),where=mb>0)
    heat=.5*(ma*(va**2-na**2)+mb*(vb**2-nb**2))
    residual=ma*(na-va)+mb*(nb-vb)
    return na,nb,heat,residual
def repartition(vs,vi,ms,mi,newmi):
    """Mass exchange between fixed-reference liquid/ice upper face partitions.
    Transferred mass carries donor velocity; mixing converts relative KE into heat."""
    dm=newmi-mi;newms=ms-dm
    impulse=dm*np.where(dm>=0,vs,vi)
    pS=ms*vs-impulse;pI=mi*vi+impulse
    ns=np.divide(pS,newms,out=np.zeros_like(vs),where=newms>1e-12)
    ni=np.divide(pI,newmi,out=np.zeros_like(vi),where=newmi>1e-12)
    eq=.5*(ms*vs**2+mi*vi**2-newms*ns**2-newmi*ni**2)
    res=pS+pI-ms*vs-mi*vi
    return ns,ni,newms,eq,res
class Transport(R04):
 def __init__(self,g,enabled=True,mixing=True):
    super().__init__(g,enabled)
    depth=np.r_[np.divide(self.hx,self.wetx,out=np.zeros_like(self.hx),where=self.wetx>0).ravel()[self.xi],np.divide(self.hy,self.wety,out=np.zeros_like(self.hy),where=self.wety>0).ravel()[self.yi]]
    self.upper=self._fm*np.minimum(1,25/depth);self.deep=self._fm-self.upper
    self.wetface=np.r_[self.wetx.ravel()[self.xi],self.wety.ravel()[self.yi]]
    self.ms=self.upper.copy();self.mi=np.zeros_like(self.upper)
    self.surf=np.zeros_like(self.upper);self.dv=np.zeros_like(self.upper);self.iv=np.zeros_like(self.upper)
    self.mixing=mixing;self.max_surface_current=0.;self.max_deep_current=0.;self.max_ice_current=0.;self.max_shear=0.;self.max_ice_face_fraction=0.;self.max_repartition_impulse_error=0.;self.max_deep_heat_exchange_Wm2=0.
    self.heat_atm_ice=0.;self.heat_atm_water=0.;self.heat_water_ice=0.;self.heat_water_deep=0.;self.heat_phase_remap=0.;self.heat_bottom=0.
    self.max_air_mass_flux=0.;self.max_ocean_mass_flux=0.;self.max_ice_mass_flux=0.
    self.max_top_exchange_coefficient=1.5
 def mechanical(self):
    air=.5*self.m*(self.u**2+self.v**2)
    oc=.5*RHO*G*self.wfrac*self.eta**2
    return float(np.mean(air+oc)+.5*np.sum(self.ms*self.surf**2+self.deep*self.dv**2+self.mi*self.iv**2)/self.m.size)
 def heat_to_cells(self,state,heat):
    np.add.at(state.ravel(),self._first,.5*heat)
    np.add.at(state.ravel(),self._second,.5*heat)
 def partition(self,E,M,S,phase):
    T,I,L,sal=phase(E,M,S)
    frac=np.divide(I,M,out=np.zeros_like(I),where=M>1e-20).ravel()
    f=.5*(frac[self._first]+frac[self._second]);newmi=self.upper*f
    self.max_ice_face_fraction=max(self.max_ice_face_fraction,float(np.max(f,initial=0)))
    self.surf,self.iv,self.ms,h,res=repartition(self.surf,self.iv,self.ms,self.mi,newmi)
    self.mi=newmi
    self.max_repartition_impulse_error=max(self.max_repartition_impulse_error,float(np.max(abs(res),initial=0)))
    self.heat_phase_remap+=float(h.sum()/self.m.size)
    self.heat_to_cells(E,h)
 def _pair(self,va,vb,ma,mb,k,dt):
    a,b,h,res=pair(va,vb,ma,mb,k,dt)
    self.max_stress_impulse_error=max(self.max_stress_impulse_error,float(np.max(abs(res),initial=0)))
    return a,b,h
 def _face_arrays(self,a):
    x=np.zeros_like(self.m);y=np.zeros_like(self.m);x.ravel()[self.xi]=a[:self._nx];y.ravel()[self.yi]=a[self._nx:]
    return x,y
 def _centers(self,a):
    x,y=self._face_arrays(a);return .5*(x+np.roll(x,1,1)),-.5*(y+np.vstack([np.zeros_like(y[:1]),y[:-1]]))
 def ocean_step(self,E,M,S,Ed,dt,phase):
    self.partition(E,M,S,phase)
    # air drag pair (surface water and sea ice separately, per face / endpoint)
    u=self.u.ravel();v=self.v.ravel();mass=self.m.ravel();heat=np.zeros_like(u)
    frac=np.divide(self.mi,self.upper,out=np.zeros_like(self.mi),where=self.upper>0)
    for axis,(lo,hi,neg) in enumerate([(0,self._nx,1),(self._nx,len(self.surf),-1)]):
      air=u if axis==0 else v
      for ids0 in [self._first,self._second]:
       ids=ids0[lo:hi];ma=mass[ids];va=air[ids]*neg;wf=self.wetface[lo:hi];f=frac[lo:hi]
       for mode,coeff,cover,mm in [('surf',.0013,1-f,self.ms),('iv',.0020,f,self.mi)]:
        arr=getattr(self,mode);vo=arr[lo:hi]
        k=.5*1.2*coeff*wf*cover*np.abs(va-vo)
        va,no,h=self._pair(va,vo,ma,mm[lo:hi],k,dt)
        arr[lo:hi]=no
        # Dissipation divided between atmosphere and upper water/ice enthalpy
        heat[ids]+=.5*h
        np.add.at(E.ravel(),ids,.5*h)
        if mode=='surf':self.heat_atm_water+=float(h.sum()/self.m.size)
        else:self.heat_atm_ice+=float(h.sum()/self.m.size)
       air[ids]=va*neg
    # quadratic interlayer drag, with coefficient as explicit candidate, not calibrated.
    k=RHO*.001*self.wetface*np.abs(self.surf-self.dv)
    self.surf,self.dv,h=self._pair(self.surf,self.dv,self.ms,self.deep,k,dt)
    self.heat_water_deep+=float(h.sum()/self.m.size);self.heat_to_cells(E,.5*h);self.heat_to_cells(Ed,.5*h)
    k=RHO*.005*self.wetface*frac*np.abs(self.surf-self.iv)
    self.surf,self.iv,h=self._pair(self.surf,self.iv,self.ms,self.mi,k,dt)
    self.heat_water_ice+=float(h.sum()/self.m.size);self.heat_to_cells(E,h)
    # barotropic common mode uses fixed combined reference inertia; relative velocities preserved.
    ov=(self.ms*self.surf+self.deep*self.dv+self.mi*self.iv)/self._fm
    ec=self.eta.ravel()[self.wi];x=np.r_[ec*np.sqrt(self._cm),ov*np.sqrt(self._fm)]
    e0=np.dot(x,x);n=len(x)
    if dt not in self._lu:
      from scipy.sparse import eye
      from scipy.sparse.linalg import splu
      J=eye(n,format='csc');self._lu[dt]=(splu(J-.5*dt*self._wave),J+.5*dt*self._wave)
    lu,mat=self._lu[dt];x=lu.solve(mat@x);e1=np.dot(x,x)
    self.max_wave_energy_error=max(self.max_wave_energy_error,abs(e1-e0)/max(1.,e0))
    self.eta.ravel()[self.wi]=x[:self._n]/np.sqrt(self._cm)
    self.max_eta_volume_error=max(self.max_eta_volume_error,abs(float(np.mean(self.eta*self.wfrac))))
    newov=x[self._n:]/np.sqrt(self._fm);delta=newov-ov
    self.surf=np.where(self.ms>1e-12,self.surf+delta,0);self.dv=np.where(self.deep>1e-12,self.dv+delta,0);self.iv=np.where(self.mi>1e-12,self.iv+delta,0)
    # bottom drag applied to deepest liquid available (shallow water has no second layer)
    deepmask=self.deep>1e-12;damp=np.exp(-dt/43200.)
    lo=.5*self.deep*self.dv**2*(1-damp*damp);self.dv*=damp
    sho=.5*self.ms*self.surf**2*(1-damp*damp)*~deepmask;self.surf=np.where(deepmask,self.surf,self.surf*damp)
    self.heat_bottom+=float((lo+sho).sum()/self.m.size);self.heat_to_cells(Ed,lo);self.heat_to_cells(E,sho)
    ov=(self.ms*self.surf+self.deep*self.dv+self.mi*self.iv)/self._fm
    self.fxv,self.fyv=self._face_arrays(ov);self.ou,self.ov=self._centers(ov)
    su,sv=self._centers(self.surf);du,dv=self._centers(self.dv);iu,iv=self._centers(self.iv)
    self.max_surface_current=max(self.max_surface_current,float(np.max(np.hypot(su,sv))));self.max_deep_current=max(self.max_deep_current,float(np.max(np.hypot(du,dv))));self.max_ice_current=max(self.max_ice_current,float(np.max(np.hypot(iu,iv))))
    self.max_current=max(self.max_current,float(np.max(np.hypot(self.ou,self.ov))))
    self.max_height=max(self.max_height,float(np.max(abs(self.eta))))
    self.shear=np.hypot(su-du,sv-dv);self.max_shear=max(self.max_shear,float(np.max(self.shear)))
    T,I,L,sal=phase(E,M,S);s=self.wfrac
    def flux(m,a):
      conc=np.divide(m,s,out=np.zeros_like(m),where=self.wet);x,y=self._face_arrays(a)
      fx=x*self.e*dt*self.wetx*np.where(x>=0,conc,np.roll(conc,-1,1));fy=y*self.n*dt*self.wety*np.where(y>=0,conc,np.roll(conc,-1,0));fy[-1]=0
      outgoing=np.maximum(fx,0)+np.maximum(-np.roll(fx,1,1),0)+np.maximum(fy,0)+np.vstack([np.zeros_like(fy[:1]),np.maximum(-fy[:-1],0)])
      if np.any(outgoing>.9*m+1e-9):raise FloatingPointError('ocean tracer CFL')
      return fx,fy
    def trans(a,fx,fy):return diff(fx*np.where(fx>=0,a,np.roll(a,-1,1)),fy*np.where(fy>=0,a,np.roll(a,-1,0)))
    fx,fy=flux(np.where(self.wet,L,0),self.surf);ix,iy=flux(np.where(self.wet,I,0),self.iv)
    self.max_ocean_mass_flux=max(self.max_ocean_mass_flux,float(np.max(abs(fx))),float(np.max(abs(fy))))
    self.max_ice_mass_flux=max(self.max_ice_mass_flux,float(np.max(abs(ix))),float(np.max(abs(iy))))
    mi=diff(ix,iy);ml=diff(fx,fy);trS=trans(np.divide(S,L,out=np.zeros_like(S),where=L>1e-20),fx,fy)
    trE=trans(CP*T,fx,fy)+trans(CI*T-LF,ix,iy)
    self.max_ice_error=max(self.max_ice_error,abs(float(mi.mean())))
    # Conservative symmetric deep sensible-heat exchange from deep current magnitude.
    # This is mixing (not solved deep mass or enthalpy advection); each pair swaps equal volume.
    xx,yy=self._face_arrays(self.dv)
    CD=CP*RHO*150.;td=np.divide(Ed,s*CD,out=np.zeros_like(Ed),where=self.wet)
    for axis,weight,vel,metric in ((1,self.wetx,xx,self.e),(0,self.wety,yy,self.n)):
       coeff=CD*weight*np.abs(vel)*metric*dt
       # exchange <= 10% capacity per face to preserve positivity in representative layer
       coeff=np.minimum(coeff,.1*CD*np.minimum(s,np.roll(s,-1,axis=axis)))
       if axis==0:coeff[-1]=0
       tr=coeff*(td-np.roll(td,-1,axis=axis))
       Ed+=np.roll(tr,1,axis=axis)-tr
    return E+trE,M+mi+ml,S+trS,Ed,heat.reshape(self.m.shape)
 def vertical_coefficient(self):
    # reference closure unchanged at zero shear; sensitivity-only additional heat exchange.
    k=1.5+np.minimum(10,RHO*CP*1e-5*getattr(self,'shear',np.zeros_like(self.m))) if self.mixing else np.full_like(self.m,1.5)
    self.max_top_exchange_coefficient=max(self.max_top_exchange_coefficient,float(np.max(k)))
    return k
 def step(self,A,q,E,M,S,Ed,seconds,phase,dtmax):
    if not self.enabled:return A,q,E,M,S,Ed
    old=(float(A.mean()+E.mean()+Ed.mean()+LV*q.mean())+self.mechanical(),float(q.mean()+M.mean()),float(S.mean()))
    n=int(np.ceil(seconds/dtmax));dt=seconds/n
    for _ in range(n):
      A,q=self.air_step(A,q,dt);E,M,S,Ed,h=self.ocean_step(E,M,S,Ed,dt,phase);A+=h
      if not np.all(np.isfinite(E)) or min(M.min(),S.min(),q.min())<-1e-8:raise FloatingPointError('coupled nonfinite/negative mass')
    self.max_total_energy_error=max(self.max_total_energy_error,abs(float(A.mean()+E.mean()+Ed.mean()+LV*q.mean())+self.mechanical()-old[0]))
    self.max_water_error=max(self.max_water_error,abs(float(q.mean()+M.mean())-old[1]));self.max_salt_error=max(self.max_salt_error,abs(float(S.mean())-old[2]))
    return A,q,E,M,S,Ed
