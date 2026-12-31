"""LIVS candidate R03: equal-area spherical finite-volume horizontal transport.
Reduced dry-column layer with diagnostic hydrostatic pressure closure, not a GCM.
Air pressure work and kinetic energy are not coupled to R05 heat ledger.
Ocean and ice have closed wet faces; ice drift is a prescribed closure.
"""
import numpy as np
R=1250000.; G=9.81; M0=8000.; RD=287.; RHO=1025.; CP=3990.; CI=2100.; LF=334000.; C0=7.2e6

def diff(fx,fy):
    return np.roll(fx,1,axis=1)-fx+np.vstack([np.zeros_like(fy[:1]),fy[:-1]])-fy

class Transport:
    def __init__(self,g,enabled=True):
        self.g=g; self.enabled=enabled
        shape=(g.H,g.W)
        self.m=np.full(shape,M0); self.u=np.zeros(shape);self.v=np.zeros(shape)
        self.ou=np.zeros(shape);self.ov=np.zeros(shape)
        self.e=g.nslen[:,None]/g.area
        self.n=np.r_[2*np.pi*R*np.cos(g.edges[1:-1])/g.W,0][:,None]/g.area
        self.southdist=np.r_[R*np.diff(-g.lat),R*(g.lat[-2]-g.lat[-1])][:,None]
        self.wet=g.s>.05; self.wfrac=np.where(self.wet,g.s,0)
        self.wetx=np.minimum(self.wfrac,np.roll(self.wfrac,-1,1))
        self.wety=np.minimum(self.wfrac,np.roll(self.wfrac,-1,0));self.wety[-1]=0
        self.max_cfl=0.; self.max_air_speed=0.;self.max_current=0.;self.max_ice_drift=0.; self.max_height=0.
        self.dry0=float(self.m.sum()); self.max_dry_error=0.;self.max_heat_error=0.;self.max_water_error=0.;self.max_salt_error=0.;self.max_ice_error=0.; self.max_air_mass_flux=0.;self.max_ocean_mass_flux=0.;self.max_ice_mass_flux=0.;self.min_air_mass=M0
    def gradient(self,a,wet=False):
        if not wet:
            return self.g.gradients(a)
        left=np.roll(a,1,1); right=np.roll(a,-1,1);n=np.roll(a,1,0);s=np.roll(a,-1,0)
        left=np.where(np.roll(self.wetx,1,1)>0,left,a); right=np.where(self.wetx>0,right,a)
        n=np.where(np.vstack([np.zeros_like(self.wety[:1]),self.wety[:-1]])>0,n,a);s=np.where(self.wety>0,s,a)
        return (right-left)/(2*self.g.ewlen[:,None]),(n-s)/(np.r_[self.southdist[0,0],self.southdist[:-1,0]]+self.southdist[:,0])[:,None]
    def air_step(self,A,q,dt):
        m,u,v=self.m,self.u,self.v; T=A/(C0*m/M0)
        # Column pressure integral; thermal anomaly and mass enter together.
        p=RD*(m+q)*(T+273.15)
        c=np.sqrt(RD*np.maximum(T+273.15,100))
        ur=np.roll(u,-1,1);vs=-v; vsr=np.roll(vs,-1,0)
        ax=np.maximum(abs(u)+c,np.roll(abs(u)+c,-1,1));ay=np.maximum(abs(vs)+c,np.roll(abs(vs)+c,-1,0))
        fx=.5*(m*u+np.roll(m*u,-1,1)-ax*(np.roll(m,-1,1)-m))*self.e*dt
        fy=.5*(m*vs+np.roll(m*vs,-1,0)-ay*(np.roll(m,-1,0)-m))*self.n*dt
        fy[-1]=0
        # Rusanov mass diffusion and shared upwind mass flux transport the tracers.
        def adv(a):
            x=a/m; return a+diff(fx*np.where(fx>=0,x,np.roll(x,-1,1)),fy*np.where(fy>=0,x,np.roll(x,-1,0)))
        mm=m+diff(fx,fy); Aq=adv(A); qq=adv(q)
        if mm.min()<=0 or qq.min()<-1e-10: raise FloatingPointError('air positivity')
        # Pressure gradient in flux-form with cell metric balance (constant pressure gives zero).
        px,py=self.gradient(p); mx=adv(m*u);my=adv(m*v)
        u1=(mx-dt*px)/mm;v1=(my-dt*py)/mm
        # Exact rotation + linear dissipation; curvature is local horizontal basis transport.
        theta=(self.g.f+u1*np.tan(self.g.lat[:,None])/R)*dt
        damp=np.exp(-dt/18000.);self.u=damp*(u1*np.cos(theta)+v1*np.sin(theta));self.v=damp*(v1*np.cos(theta)-u1*np.sin(theta))
        self.m=mm
        cfl=float(np.max((abs(u)+c)*self.e*dt+(abs(v)+c)*(self.n+np.vstack([np.zeros_like(self.n[:1]),self.n[:-1]]))*dt/2))
        self.max_cfl=max(self.max_cfl,cfl)
        if cfl>.78:raise FloatingPointError(f'air CFL {cfl}')
        self.max_air_mass_flux=max(self.max_air_mass_flux,float(np.max(abs(fx))),float(np.max(abs(fy))))
        self.min_air_mass=min(self.min_air_mass,float(mm.min()));self.max_dry_error=max(self.max_dry_error,abs(float(mm.sum())-self.dry0)/mm.size)
        self.max_air_speed=max(self.max_air_speed,float(np.max(np.hypot(self.u,self.v))))
        return Aq,qq
    def ocean_step(self,E,M,S,dt,phase):
        T,I,L,sal=phase(E,M,S);s=self.wfrac
        h=np.divide(M-s*RHO*25,RHO*s,out=np.zeros_like(M),where=self.wet)
        hx,hy=self.gradient(h,wet=True)
        # wind stress on mixed layer; local transfer coefficient is an uncalibrated closure
        ws=np.hypot(self.u,self.v); stress=1.2*.0013*ws
        a=-G*hx+stress*self.u/(RHO*25);b=-G*hy+stress*self.v/(RHO*25)
        ux=self.ou+dt*a;vy=self.ov+dt*b; th=self.g.f*dt; damp=np.exp(-dt/43200.)
        self.ou=np.where(self.wet,damp*(ux*np.cos(th)+vy*np.sin(th)),0)
        self.ov=np.where(self.wet,damp*(vy*np.cos(th)-ux*np.sin(th)),0)
        self.max_height=max(self.max_height,float(np.max(abs(h))))
        self.max_current=max(self.max_current,float(np.max(np.hypot(self.ou,self.ov))))
        def flux(m,u,v):
            x=.5*(u+np.roll(u,-1,1));y=-.5*(v+np.roll(v,-1,0))
            conc=np.divide(m,s,out=np.zeros_like(m),where=self.wet)
            fx=x*self.e*dt*self.wetx*np.where(x>=0,conc,np.roll(conc,-1,1))
            fy=y*self.n*dt*self.wety*np.where(y>=0,conc,np.roll(conc,-1,0));fy[-1]=0
            outgoing=np.maximum(fx,0)+np.maximum(-np.roll(fx,1,1),0)+np.maximum(fy,0)+np.vstack([np.zeros_like(fy[:1]),np.maximum(-fy[:-1],0)])
            fac=np.minimum(1,np.divide(.45*m,outgoing,out=np.ones_like(m),where=outgoing>0))
            return fx*np.where(fx>=0,fac,np.roll(fac,-1,1)),fy*np.where(fy>=0,fac,np.roll(fac,-1,0))
        def trans(a,fx,fy):
            return diff(fx*np.where(fx>=0,a,np.roll(a,-1,1)),fy*np.where(fy>=0,a,np.roll(a,-1,0)))
        # retain coast fractional cells below threshold; no land/wet-face leak
        fx,fy=flux(np.where(self.wet,L,0),self.ou,self.ov)
        siu=self.ou+.02*self.u;siv=self.ov+.02*self.v
        self.max_ice_drift=max(self.max_ice_drift,float(np.max(np.where(self.wet,np.hypot(siu,siv),0))))
        ix,iy=flux(np.where(self.wet,I,0),siu,siv)
        self.max_ocean_mass_flux=max(self.max_ocean_mass_flux,float(np.max(abs(fx))),float(np.max(abs(fy))))
        self.max_ice_mass_flux=max(self.max_ice_mass_flux,float(np.max(abs(ix))),float(np.max(abs(iy))))
        Mi=diff(ix,iy); Ml=diff(fx,fy)
        trS=trans(np.divide(S,L,out=np.zeros_like(S),where=L>1e-20),fx,fy)
        trE=trans(CP*T,fx,fy)+trans(CI*T-LF,ix,iy)
        self.max_ice_error=max(self.max_ice_error,abs(float(Mi.mean())))
        return E+trE,M+Mi+Ml,S+trS
    def step(self,A,q,E,M,S,seconds,phase,dtmax):
        if not self.enabled:return A,q,E,M,S
        old=(float(A.mean()+E.mean()),float(q.mean()+M.mean()),float(S.mean()))
        n=int(np.ceil(seconds/dtmax));dt=seconds/n
        for _ in range(n):
            A,q=self.air_step(A,q,dt)
            E,M,S=self.ocean_step(E,M,S,dt,phase)
            if not np.all(np.isfinite(E)) or min(M.min(),S.min(),q.min())<-1e-8:raise FloatingPointError('coupled nonfinite/negative mass')
        self.max_heat_error=max(self.max_heat_error,abs(float(A.mean()+E.mean())-old[0]))
        self.max_water_error=max(self.max_water_error,abs(float(q.mean()+M.mean())-old[1]))
        self.max_salt_error=max(self.max_salt_error,abs(float(S.mean())-old[2]))
        return A,q,E,M,S
    def metrics(self):return {k:v for k,v in vars(self).items() if k.startswith(('max_','min_'))}
