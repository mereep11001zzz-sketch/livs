"""Williamson et al. 1992 SWTC2, axis-aligned (alpha=0) symmetry-reduced Earth test.
Time-integrate inviscid rotating shallow-water equations on the entire latitude
range. Not the non-axisymmetric solver or a baroclinic atmosphere."""
import numpy as np,json
A=6.37122e6; OMEGA=7.292e-5;G=9.80616;U0=2*np.pi*A/(12*86400);H0=29400/G
def run(n,order,case='steady',dur=5*86400,dtfactor=1):
 e=np.linspace(-np.pi/2,np.pi/2,n+1);p=(e[:-1]+e[1:])/2;d=np.pi/n
 w=np.diff(np.sin(e));f=2*OMEGA*np.sin(p);co=np.cos(e);co[0]=co[-1]=0
 u0=U0*np.cos(p);h0=H0-(A*OMEGA*U0+.5*U0**2)/G*np.sin(p)**2
 if case=='rest':u0=np.zeros(n);h0=np.full(n,H0)
 elif case=='bump':u0=np.zeros(n);h0=H0*(1+.001*np.cos(p)**2)
 y=np.stack([h0,u0,np.zeros(n)]); y0=y.copy()
 def der(z,parity):
   zz=np.r_[parity*z[1::-1],z,parity*z[:-3:-1]]
   return (zz[3:-1]-zz[1:-3])/(2*d) if order==2 else (zz[:-4]-8*zz[1:-3]+8*zz[3:-1]-zz[4:])/(12*d)
 def rhs(y):
   h,u,v=y
   hv=h*v
   ff=np.zeros(n+1)
   # FV latitude mass flux with edge metric; odd polar ghost for hv.
   if order==2:ff[1:-1]=.5*(hv[:-1]+hv[1:])
   else:
     zz=np.r_[-hv[0],hv,-hv[-1]]
     ff[1:-1]=(-zz[:-3]+9*zz[1:-2]+9*zz[2:-1]-zz[3:])/16
   dh=-np.diff(co*ff)/(A*w)
   du=-v/A*der(u,-1)+(f+u*np.tan(p)/A)*v
   dv=-v/A*der(v,-1)-(f+u*np.tan(p)/A)*u-G/A*der(h,1)
   return np.stack([dh,du,dv])
 def energy(y):h,u,v=y;return np.sum(w*(.5*h*(u*u+v*v)+.5*G*h*h))
 t0=rhs(y);steps=int(np.ceil(dur/(.25*A*d/(np.sqrt(G*max(h0))+U0)*dtfactor)));dt=dur/steps
 for i in range(steps):
   k1=rhs(y);k2=rhs(y+.5*dt*k1);k3=rhs(y+.5*dt*k2);k4=rhs(y+dt*k3);y+=dt*(k1+2*k2+2*k3+k4)/6
   if not np.all(np.isfinite(y)) or np.min(y[0])<=0: raise ValueError('nonpositive or unstable')
 h,u,v=y;rm=lambda x:float(np.sqrt(np.sum(w*x*x)/np.sum(w)))
 return {'n':n,'order':order,'case':case,'duration_s':dur,'steps':steps,'dt_s':dt,'height_l2_rel':rm(h-h0)/rm(h0),'height_max_abs_m':float(np.max(abs(h-h0))),'u_l2_m_s':rm(u-u0),'v_l2_m_s':rm(v),'v_max_m_s':float(np.max(abs(v))),'initial_v_tendency_l2':rm(t0[2]),'mass_rel':float(np.sum(w*(h-h0))/np.sum(w*h0)),'energy_rel':float((energy(y)-energy(y0))/energy(y0))}
rows=[]
for n in [16,32,64,128,256]:
 for order in [2,4]:
  rows.append(run(n,order))
for n in [32,64,128]:
 for order in [2,4]:
  for case in ['rest','bump']:rows.append(run(n,order,case,dur=86400))
for order in [2,4]:rows.append(run(64,order,dtfactor=.5))
open('sphere-results.json','w').write(json.dumps(rows,indent=2)+'\n')
for x in rows:print(x)
