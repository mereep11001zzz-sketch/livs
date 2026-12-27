"""Import old actual wind fields, project net face flux to discrete divergence-free.
This is a constrained transport sensitivity, not meteorological momentum."""
import runpy,numpy as np,json
from pathlib import Path
from scipy.fft import dct,idct,fft,ifft
P=Path('w139-hydro'); d=runpy.run_path(str(P/'old-common.py'));fields=d['fields'];H=d['CH'];W=d['CW'];advect=d['advect'];L=d['L'];lat=d['lat'];lon=d['lon']
def project(f):
 e=f[0]-np.roll(f[1],-1,axis=1)
 s=np.zeros((H,W));s[:-1]=f[3,:-1]-f[2,1:]
 div=e-np.roll(e,1,axis=1)+s-np.vstack([np.zeros((1,W)),s[:-1]])
 a=dct(div,type=2,axis=0,norm='ortho');spec=fft(a,axis=1)
 lam=-4*np.sin(np.pi*np.arange(W)/W)[None,:]**2-4*np.sin(np.pi*np.arange(H)/(2*H))[:,None]**2;lam[0,0]=1.
 spec/=lam;spec[0,0]=0
 phi=idct(ifft(spec,axis=1).real,type=2,axis=0,norm='ortho')
 ep=e-(np.roll(phi,-1,axis=1)-phi);sp=s.copy();sp[:-1]-=phi[1:]-phi[:-1];sp[-1]=0
 symE=np.minimum(f[0],np.roll(f[1],-1,axis=1));symS=np.zeros_like(s);symS[:-1]=np.minimum(f[3,:-1],f[2,1:])
 b=np.zeros_like(f);b[0]=symE+np.maximum(ep,0);b[1]=np.roll(symE+np.maximum(-ep,0),1,axis=1);b[3]=symS+np.maximum(sp,0);b[2,1:]=(symS+np.maximum(-sp,0))[:-1]
 factor=min(1,.98/float(b.sum(0).max()));b*=factor
 return b,dict(original_divergence_rms=float(np.sqrt(np.mean(div**2))),projected_divergence_max=float(np.max(np.abs(ep-np.roll(ep,1,axis=1)+sp-np.vstack([np.zeros((1,W)),sp[:-1]])))),CFL_factor=factor,max_out=float(b.sum(0).max()),net_face_change_rms=float(np.sqrt(np.mean((ep-e)**2+(sp-s)**2))))
rows=[];balanced=[]
for j,f in enumerate(fields):
 proj,stats=project(f['flows']);balanced.append(proj)
 q0=np.ones((H,W));old=advect(q0,f['flows'],f['polarmix']);new=advect(q0,proj,f['polarmix'])
 # iterate same forcing 128 steps, uniform dye is a dry-column proxy.
 q=q0.copy();p=q0.copy()
 first=None
 for t in range(128):
  q=advect(q,f['flows'],f['polarmix']);p=advect(p,proj,f['polarmix'])
  if first is None and q.max()>2:first=t+1
 ii=int(np.argmax(q));y,c=divmod(ii,W)
 assert np.max(np.abs(p-1))<1e-8
 rows.append(dict(season=j,**stats,old_uniform_one_step_max=float(old.max()),old_uniform_one_step_min=float(old.min()),old_uniform_128_step_max=float(q.max()),old_uniform_128_step_min=float(q.min()),old_first_gt_2x_step=first,old_max_location=dict(lat=float(lat[y]),lon=float(lon[c]),land_fraction=float(L[y,c])),balanced_uniform_128_max_error=float(np.max(np.abs(p-1))),old_mass_error=float(q.sum()-q0.sum())))
np.savez_compressed(P/'source/balanced-flows.npz',flows=np.stack(balanced))
(P/'wind-projection-audit.json').write_text(json.dumps(rows,indent=2));print(rows)
