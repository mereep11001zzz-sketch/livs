"""Global linear dry shallow-water atmosphere diagnostic (not coupled moist circulation).
Equal-area sphere, constant equivalent depth 8000 m and actual LIVS radius/day.
Mass proxy (column depth) updated via shared face flux; Coriolis, pressure and Rayleigh drag."""
from pathlib import Path
import numpy as np,json
P=Path(__file__).resolve().parent
R=1250000.;D=8000.;g=9.81;omega=2*np.pi/86400;H,W=75,150
lat=np.arcsin(1-2*(np.arange(H)+.5)/H); lon=(np.arange(W)+.5)*2*np.pi/W-np.pi;edges=np.arcsin(np.clip(1-2*np.arange(H+1)/H,-1,1))
A=4*np.pi*R*R/(H*W);dx=R*np.cos(lat)*2*np.pi/W;dd=R*np.diff(-lat)
Le=R*np.diff(-edges);Ls=2*np.pi*R*np.cos(edges[1:])/W
f=2*omega*np.sin(lat)[:,None];fs=(f+np.vstack([f[1:],f[-1:]]))/2
shape=(H,W)
def south(a):return np.vstack([a[1:],a[-1:]])
def north0(a):return np.vstack([np.zeros((1,W)),a[:-1]])
def run(name,dt,amp,factor=1,hours=6):
 c=np.sqrt(g*D);cfl=dt*c*np.sqrt(1/dx.min()**2+1/dd.min()**2);assert cfl<.6
 lam,phi=np.meshgrid(lon,lat);eta=amp*np.exp(-((phi-.3)/.28)**2-((lam-.4)/.35)**2);eta-=eta.mean();eta0=eta.copy();u=np.zeros(shape);v=u.copy();mass0=eta.sum()*A
 r=1/21600; maxres=maxspd=0.
 for n in range(int(hours*3600/dt)):
  # v is southward; pressure gradient uses exact center arc distance
  vc=(v+north0(v))/2;uc=(u+np.roll(u,1,1))/2
  du=-g*(np.roll(eta,-1,1)-eta)/dx[:,None]-factor*f*(vc+np.roll(vc,-1,1))/2
  dv=-g*(south(eta)-eta)/np.r_[dd,dd[-1]][:,None]+factor*fs*(uc+south(uc))/2
  u=(u+dt*du)/(1+r*dt);v=(v+dt*dv)/(1+r*dt);v[-1]=0.
  Fe=D*u*Le[:,None];Fs=D*v*Ls[:,None];Fs[-1]=0.
  eta-=dt*(Fe-np.roll(Fe,1,1)+Fs-north0(Fs))/A
  maxres=max(maxres,abs(eta.sum()*A-mass0));maxspd=max(maxspd,float(np.max(np.hypot(u,v))))
  assert np.all(D+eta>0) and np.isfinite(eta).all()
 np.savez_compressed(P/f'air-{name}.npz',eta=eta,initial_eta=eta0,u=u,v=v,lon=np.degrees(lon),lat=np.degrees(lat))
 return {'name':name,'dt_s':dt,'hours':hours,'perturbation_m':amp,'max_volume_residual_m3':maxres,'relative_volume_residual':maxres/(H*W*D*A),'max_south_polar_normal_mps':float(abs(v[-1]).max()),'max_speed_mps':maxspd,'eta_rms_m':float(np.sqrt(np.mean(eta**2))),'CFL':float(cfl),'coupled_climate':False}
if __name__=='__main__':
 # Courant cap from smallest edge metric; use 6s and 3s.
 rs=[run('rest6',6,0),run('wave6',6,20),run('wave3',3,20),run('wave_no_rotation6',6,20,0)]
 a=np.load(P/'air-wave6.npz');b=np.load(P/'air-wave3.npz');c=np.load(P/'air-wave_no_rotation6.npz')
 v={'cases':rs,'time_refinement_eta_RMS_m':float(np.sqrt(np.mean((a['eta']-b['eta'])**2))),'time_refinement_u_RMS_mps':float(np.sqrt(np.mean((a['u']-b['u'])**2))),'rotation_effect_eta_RMS_m':float(np.sqrt(np.mean((a['eta']-c['eta'])**2))),'full_moist_dynamics':False}
 (P/'air-audit.json').write_text(json.dumps(v,indent=2));print(v)
