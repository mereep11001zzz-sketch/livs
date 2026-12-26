from pathlib import Path
import numpy as np,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
import air124 as a
p=Path(__file__).resolve().parent;d=json.loads((p/'review.json').read_text());z=np.load(p/'traces.npz');rows=d['trials']
colors={'stable':'#2c7bb6','neutral':'#666666','unstable':'#d95f02'}
fig,ax=plt.subplots(2,2,figsize=(13,8),layout='constrained')
for r in rows:
    q=z[r['key']+'_series'];lab=r['label'];col=colors[lab]
    if r['nz']==24 and r['dt']==.045 and r['duration']==54:
        if r['method']=='w123':ax[0,0].plot(q[:,0],q[:,1],color=col,ls='--',lw=2,label='W123 '+lab)
        if r['method']=='hllc' and r['order']==2:ax[0,0].plot(q[:,0],q[:,1],color=col,lw=2.5,label='W124 '+lab)
    if r['duration']==180:ax[0,1].plot(q[:,0],q[:,2],color=col,lw=2.4,label=lab)
ax[0,0].set(title='Matched 54 s: actual vertical velocity',xlabel='Physical time (s)',ylabel='RMS w (m/s)');ax[0,0].legend(ncol=2,fontsize=8,loc='best');ax[0,0].grid(alpha=.2)
ax[0,1].axhline(1,color='0.8',lw=1);ax[0,1].set(title='180 s: measured initial-mode projection',xlabel='Physical time (s)',ylabel='Amplitude / initial amplitude');ax[0,1].legend();ax[0,1].grid(alpha=.2)
long=[r for r in rows if r['duration']==180 and r['label']=='unstable'][0];U=z[long['key']+'_end'];R=a.refs(24,48,lapse=.013)
rho,u,w,pres,tag=a.primitive(U,R['zc'][:,None])
m=np.max(abs(w));im=ax[1,0].imshow(w,origin='lower',extent=[0,4.8,0,2.4],cmap='RdBu_r',norm=TwoSlopeNorm(vmin=-m,vcenter=0,vmax=m),aspect='equal')
fig.colorbar(im,ax=ax[1,0],label='Vertical w (m/s)',shrink=.83);ax[1,0].set(title='Unstable gas flow at 180 s (no forcing)',xlabel='x (km)',ylabel='z (km)')
sp=[r for r in rows if r['method']=='hllc' and r['order']==2 and r['label']=='unstable' and r['duration']==54 and ((r['nz']==12 and r['dt']==.09) or (r['nz']==24 and r['dt']==.045) or (r['nz']==48 and r['dt']==.0225))]
sp=sorted(sp,key=lambda r:r['nz'])
ax[1,1].plot([2400/r['nz'] for r in sp],[r['mode_end'] for r in sp],'-o',color=colors['unstable'],lw=2)
ax[1,1].axhline(sp[0]['Boussinesq_midpoint_approx_mode'],ls='--',color='0.4',label='Boussinesq approximation')
ax[1,1].invert_xaxis();ax[1,1].set(title='Spatial refinement (same domain, 54 s)',xlabel='Cell size (m)',ylabel='Mode amplitude ratio');ax[1,1].grid(alpha=.2);ax[1,1].legend(fontsize=9)
fig.suptitle('LIVS WORLD124 | dry compressible convective growth after numerical diffusion reduction',fontsize=15,fontweight='bold')
fig.savefig(p.parent/'w124-air-growth'/'LIVS-WORLD124-dry-growth.png',dpi=160)
