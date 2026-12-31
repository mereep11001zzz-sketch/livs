"""Alternative staggered face momentum: actual fractional coast, 25m uniform depth.
Linear candidate, sequential explicit staggered update (symplectic Euler pressure step); not global R03.
No dynamic density, real bathymetry, phase or external heat; rotation interpolated.
"""
import numpy as np,json
from coupled import Grid
from transport import RHO,G
D=25.;drag=1/43200.
def run(H,dt,wind):
 g=Grid(H,2*H,21600);shape=(H,2*H);s=np.where(g.s>.05,g.s,0);wet=s>0
 wx=np.minimum(s,np.roll(s,-1,1));wy=np.minimum(s,np.roll(s,-1,0));wy[-1]=0
 e=g.nslen[:,None]/g.area;n=np.r_[2*np.pi*1250000*np.cos(g.edges[1:-1])/g.W,0][:,None]/g.area
 dx=g.ewlen[:,None];dy=np.r_[1250000*np.diff(-g.lat),1.][:,None]
 u=np.zeros(shape);v=np.zeros(shape) # east/south face velocity
 lat=np.degrees(g.lat)[:,None];lon=np.degrees(g.lon)[None,:]
 eta=np.zeros(shape) if wind else .10*np.exp(-((lat+15)**2+(lon+140)**2)/(2*9**2))*wet
 init_mass=float(np.sum(eta*s));max_mass=0.;maxh=float(abs(eta).max());maxc=0.
 def centered():
  ul=np.roll(u,1,1); vn=np.vstack([np.zeros_like(v[:1]),v[:-1]])
  return .5*(u+ul),.5*(v+vn)
 def mech():
  return float(np.mean(.5*RHO*G*s*eta*eta+.5*RHO*D*(wx*u*u+wy*v*v)))
 e0=mech();maxe=e0
 for i in range(round(86400/dt)):
  uc,vc=centered()
  # v positive south; f x vector rotation east->south.
  fx=.5*(g.f+g.f)
  fy=.5*(g.f+np.roll(g.f,-1,0))
  a=-G*(np.roll(eta,-1,1)-eta)/dx
  b=-G*(np.roll(eta,-1,0)-eta)/dy
  ux=u+dt*(a-fx*.5*(vc+np.roll(vc,-1,1))+(1.2*.0013*wind*abs(wind)/(RHO*D)))
  vv=v+dt*(b+fy*.5*(uc+np.roll(uc,-1,0)))
  u=np.where(wx>0,ux/(1+drag*dt),0);v=np.where(wy>0,vv/(1+drag*dt),0)
  flx=u*D*wx*e;fly=v*D*wy*n
  change=np.roll(flx,1,1)-flx+np.vstack([np.zeros_like(fly[:1]),fly[:-1]])-fly
  eta+=np.divide(dt*change,s,out=np.zeros_like(s),where=wet)
  max_mass=max(max_mass,abs(float(np.sum(eta*s))-init_mass)/eta.size)
  uc,vc=centered();maxc=max(maxc,float(np.max(np.where(wet,np.hypot(uc,vc),0))))
  maxh=max(maxh,float(np.max(abs(eta))));maxe=max(maxe,mech())
 uc,vc=centered();idx=np.unravel_index(np.argmax(np.where(wet,np.hypot(uc,vc),0)),shape)
 return {'H':H,'dt':dt,'wind_mps':wind,'max_height_m':maxh,'max_center_current_mps':maxc,'final_max_center_current_wet_fraction':float(s[idx]),'max_water_height_area_residual_m':max_mass,'max_mech_energy_ratio':maxe/e0 if e0 else None,'final_mech_energy_ratio':mech()/e0 if e0 else None}
if __name__=='__main__':
 r=[run(h,dt,w) for h,dt in [(15,60),(30,25),(30,12.5)] for w in [0,10]]
 print(json.dumps(r,indent=2));open('staggered-ocean-fixture.json','w').write(json.dumps(r,indent=2)+'\n')
