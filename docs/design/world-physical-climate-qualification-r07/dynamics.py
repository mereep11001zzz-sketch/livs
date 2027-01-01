"""Independent dry 1D conservation/analytic tests, not a full spherical atmospheric solver."""
import numpy as np,json
R=1250000.;M0=4000.;RD=287.;CV=1000.;GAMMA=1+RD/CV;T0=280.;SHIFT=273.15;P0=RD*M0*T0;C=np.sqrt(GAMMA*RD*T0)
def init(m,u,p): return np.stack([m,m*u,p/(GAMMA-1)+.5*m*u*u])
def state(U):
 m,j,E=U; u=j/m;p=(GAMMA-1)*(E-.5*j*u)
 assert np.min(m)>0 and np.min(p)>0
 return m,u,p
def physical(U):
 m,u,p=state(U);return np.stack([m*u,m*u*u+p,(U[2]+p)*u])
def div(f,dt,dx):return (np.roll(f,1,axis=-1)-f)*dt/dx
def r06(U,dt,dx):
    # Equivalent 1D dry R06 update with the heat datum restored to absolute.
    # Linear damping/rotation excluded in both inviscid tests.
    m,u,p=state(U);T=p/(RD*m);r=lambda x:np.roll(x,-1)
    c=np.sqrt(1.32*RD*T)
    flux=.5*(m*u+r(m*u)-np.maximum(abs(u)+c,r(abs(u)+c))*(r(m)-m))
    def adv(a):
        x=a/m;return a+div(flux*np.where(flux>=0,x,r(x)),dt,dx)
    m1=m+div(flux,dt,dx);j1=adv(U[1])-dt*(r(p)-np.roll(p,1))/(2*dx)
    E1=adv(U[2])+div(.25*(p+r(p))*(u+r(u)),dt,dx)
    return np.stack([m1,j1,E1])
def hllc_flux(L,Rr):
    ml,ul,pl=state(L);mr,ur,pr=state(Rr)
    cl=np.sqrt(GAMMA*pl/ml);cr=np.sqrt(GAMMA*pr/mr)
    sl=np.minimum(ul-cl,ur-cr);sr=np.maximum(ul+cl,ur+cr)
    ss=(pr-pl+ml*ul*(sl-ul)-mr*ur*(sr-ur))/(ml*(sl-ul)-mr*(sr-ur))
    def star(m,u,p,E,s):
      ms=m*(s-u)/(s-ss)
      return np.stack([ms,ms*ss,ms*(E/m+(ss-u)*(ss+p/(m*(s-u))))])
    fl,fr=physical(L),physical(Rr)
    fsL=fl+sl*(star(ml,ul,pl,L[2],sl)-L);fsR=fr+sr*(star(mr,ur,pr,Rr[2],sr)-Rr)
    f=np.where(sl>=0,fl,np.where(ss>=0,fsL,np.where(sr>0,fsR,fr)))
    return f
def hllc(U,dt,dx):
    return U+div(hllc_flux(U,np.roll(U,-1,axis=-1)),dt,dx)
def muscl(U,dt,dx):
    # Limit primitive slopes to avoid unphysical contact reconstruction. SSPRK2.
    def step(U):
        Q=np.stack(state(U)); dl=Q-np.roll(Q,1,axis=-1);dr=np.roll(Q,-1,axis=-1)-Q
        slope=np.where(dl*dr>0,np.sign(dl)*np.minimum(np.minimum(2*abs(dl),2*abs(dr)),.5*abs(dl+dr)),0.)
        Ql=Q+.5*slope;Qr=np.roll(Q-.5*slope,-1,axis=-1)
        return U+div(hllc_flux(init(*Ql),init(*Qr)),dt,dx)
    return .5*(U+step(step(U)))
def solve(n,case,method,radius,dtfactor=1.):
 dx=2*np.pi*radius/n;x=(np.arange(n)+.5)*dx;k=2*np.pi/(n*dx);theta=k*x
 mean=lambda v:float(np.mean(v)); rms=lambda v:float(np.sqrt(np.mean(v*v)))
 if case=='rest':m=np.full(n,M0);u=np.zeros(n);p=np.full(n,P0);end=600.
 elif case in ['contact','moving-contact']:
    m=M0*(1+.01*np.cos(theta));u=np.full(n,0 if case=='contact' else 25.);p=np.full(n,P0);end=6000.
 elif case=='wave':
    ep=1.e-5;m=M0*(1+ep*np.cos(theta));u=C*ep*np.cos(theta);p=P0+M0*C*C*ep*np.cos(theta);end=0.25*(2*np.pi*radius)/C
 elif case=='bump':
    m=np.full(n,M0);u=np.zeros(n);p=P0*(1+.01*np.cos(theta));end=600.
 U=init(m,u,p);U0=U.copy();dt_cap=.25*dx/(C+25)*dtfactor;steps=int(np.ceil(end/dt_cap));dt=end/steps
 for _ in range(steps):U=method(U,dt,dx);state(U)
 mm,uu,pp=state(U)
 out={'radius_m':radius,'n':n,'case':case,'method':method.__name__,'steps':steps,'dt_s':dt,'elapsed_s':end,'mass_mean_rel':mean(U[0]-U0[0])/M0,'momentum_mean_normalized':mean(U[1]-U0[1])/(M0*C),'energy_mean_rel':mean(U[2]-U0[2])/mean(U0[2]),'pressure_max_ppm':float(np.max(abs(pp/P0-1))*1e6),'max_speed_m_s':float(np.max(abs(uu)))}
 if case in ('contact','moving-contact'):
    mexact=M0*(1+.01*np.cos(k*(x-u[0]*end)))
    out['mass_relative_shape_l2']=rms(mm-mexact)/rms(mexact-M0)
    out['speed_error_max_m_s']=float(np.max(abs(uu-u)))
 if case=='wave':
    exact=np.cos(k*(x-C*end));out['wave_mass_l2']=rms((mm/M0-1)/ep-exact)/rms(exact);out['wave_velocity_l2']=rms(uu/(C*ep)-exact)/rms(exact);out['wave_pressure_l2']=rms((pp-P0)/(M0*C*C*ep)-exact)/rms(exact)
 return out
rows=[]
for radius in [1250000.,6371220.]:
 for n in [20,40,80,160]:
  for case in ['rest','contact','moving-contact','wave','bump']:
   for f in [r06,hllc,muscl]:
    rows.append(solve(n,case,f,radius))
# matched time refinement at N=80, same grid.
for case in ['contact','wave']:
 for f in [r06,hllc,muscl]:rows.append(solve(80,case,f,1250000.,.5))
open('dynamics-results.json','w').write(json.dumps(rows,indent=2)+'\n')
for row in rows:
 if row['radius_m']==1250000 and row['n'] in (20,80,160) and row['case'] in ('contact','wave'):
  print(row)
