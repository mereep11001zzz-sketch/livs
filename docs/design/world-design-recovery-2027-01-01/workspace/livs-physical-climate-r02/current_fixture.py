"""Regional linear rotating shallow-water fixture, fixed actual bathymetry excerpt.
Simple hydrostatic barotropic momentum, no global coupling, no tides, no stratification."""
from pathlib import Path
import numpy as np,json,time
P=Path(__file__).resolve().parent;B=P.parent
F=np.load(B/'livs-minashiro-south-r02/N08-geography-design-r02.npz')
H,W=150,300; R=1.25e6; G=9.81; rho=1025.;OMEGA=2*np.pi/86400
s=F['sea'];z=F['z'].astype(float)
def agg(a):return a.reshape(150,10,300,10).mean((1,3))
S=agg(s);D=agg(np.where(s,-z,0))/np.maximum(S,1e-30)
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H)); lon=(np.arange(W)+.5)*360/W-180
iy=np.flatnonzero((lat>23)&(lat<40));ix=np.flatnonzero((lon>119)&(lon<153));wet=S[np.ix_(iy,ix)]>.7; dep=np.where(wet,D[np.ix_(iy,ix)],0)
# Fixed tangent-plane approximation at regional center. Bathymetry as sampled; no artificial depth cap.
dx=R*np.cos(np.radians(lat[iy].mean()))*2*np.pi/W;dy=R*np.radians(abs(np.mean(np.diff(lat[iy]))))
shape=wet.shape;hy=np.zeros_like(dep);hx=np.zeros_like(dep)
hx[:,:-1]=np.minimum(dep[:,:-1],dep[:,1:]);hy[:-1]=np.minimum(dep[:-1],dep[1:])
def ux(x):return np.concatenate([x[:,1:],np.zeros((shape[0],1))],1)
def uy(x):return np.concatenate([x[1:],np.zeros((1,shape[1]))],0)
def wx(x):return np.concatenate([np.zeros((shape[0],1)),x[:,:-1]],1)
def wy(x):return np.concatenate([np.zeros((1,shape[1])),x[:-1]],0)
def interp(u,v):
 vc=(v+wy(v))/2;uc=(u+wx(u))/2
 return (vc+ux(vc))/2,(uc+uy(uc))/2
def run(label,dt,wind,sign=1,days=2):
 f=sign*2*OMEGA*np.sin(np.radians(lat[iy].mean()));r=1/86400
 assert dt*np.sqrt(G*dep.max())*np.sqrt(dx**-2+dy**-2)<.6
 eta=np.zeros(shape);u=eta.copy();v=eta.copy();eta0=eta.copy();maxmass=0.;maxbound=0.;ener=[];maxspeed=0.
 # closed domain, ramped uniform eastward wind stress over 6h
 for step in range(int(days*86400/dt)):
  tau=wind*min(1.,step*dt/21600)
  vc,uc=interp(u,v)
  ax= -G*(ux(eta)-eta)/dx -f*vc +np.divide(tau,rho*hx,out=np.zeros_like(hx),where=hx>0)
  ay= -G*(uy(eta)-eta)/dy +f*uc
  up=np.where(hx>0,(u+dt*ax)/(1+r*dt),0);vp=np.where(hy>0,(v+dt*ay)/(1+r*dt),0)
  # gravity-wave forward-backward update, shared flux exact opposite signs
  fx=hx*up;fy=hy*vp;eta-=dt*((fx-wx(fx))/dx+(fy-wy(fy))/dy);u,v=up,vp;eta=np.where(wet,eta,0)
  maxmass=max(maxmass,abs(float(np.sum(eta)*dx*dy)));maxbound=max(maxbound,float(np.max(abs(u[hx==0]))),float(np.max(abs(v[hy==0]))))
  maxspeed=max(maxspeed,float(np.max(np.hypot((u+wx(u))/2,(v+wy(v))/2))))
  assert np.isfinite(eta).all() and np.all(dep[wet]+eta[wet]>0)
  if step%int(3600/dt)==0:
   # linearized mechanical energy diagnostic, no claim of exact discrete energy
   E=rho*dx*dy*.5*(G*np.sum(eta**2)+np.sum(hx*u*u)+np.sum(hy*v*v))
   ener.append([step*dt,E,maxspeed])
 np.savez_compressed(P/f'current-{label}.npz',eta=eta,u=u,v=v,depth=dep,wet=wet,lat=lat[iy],lon=lon[ix],energy=np.array(ener))
 return {'label':label,'dt_s':dt,'days':days,'wind_stress_N_m2':wind,'coriolis_per_s':f,'max_volume_residual_m3':maxmass,'relative_volume_residual':maxmass/(dep.sum()*dx*dy),'max_closed_face_velocity':maxbound,'max_speed_m_s':maxspeed,'eta_rms_m':float(np.sqrt(np.mean(eta[wet]**2))),'wet_cells':int(wet.sum()),'depth_range_m':[float(dep[wet].min()),float(dep[wet].max())],'CFL':float(dt*np.sqrt(G*dep.max())*np.sqrt(dx**-2+dy**-2)),'east_mean_mps':float(u[hx>0].mean()),'south_mean_mps':float(v[hy>0].mean()),'qualified_global_current':False}
if __name__=='__main__':
 r=[run('rest20',20,0),run('wind20',20,.08),run('wind10',10,.08),run('reverse20',20,-.08),run('fnegative20',20,.08,-1)]
 a=np.load(P/'current-wind20.npz');b=np.load(P/'current-wind10.npz');c=np.load(P/'current-reverse20.npz')
 v={'cases':r,'geometry':{'lat':lat[iy].tolist(),'lon':lon[ix].tolist(),'dx_m':dx,'dy_m':dy},'wind20_vs_10_eta_RMS_m':float(np.sqrt(np.mean((a['eta']-b['eta'])**2))),'wind20_vs_10_u_RMS_mps':float(np.sqrt(np.mean((a['u']-b['u'])**2))),'reverse_wind_linearity_eta_RMS_m':float(np.sqrt(np.mean((a['eta']+c['eta'])**2))),'global_model_coupling':False}
 (P/'current-audit.json').write_text(json.dumps(v,indent=2));print(v,flush=True)
