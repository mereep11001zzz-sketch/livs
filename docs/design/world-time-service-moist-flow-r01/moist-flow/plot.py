from pathlib import Path
import numpy as np,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent;d=json.loads((P/'review.json').read_text());z=np.load(P/'traces.npz');runs=d['moist_runs']
fig,ax=plt.subplots(2,2,figsize=(12.8,8.5),layout='constrained')
for r in runs:
    t=z[r['key']+'_series'];lab=f"{r['nz']}x{r['nx']} ({3200/r['nx']:.0f}m)"
    ax[0,0].plot(t[:,0],t[:,11],lw=2,label='condensation '+lab)
    ax[0,0].plot(t[:,0],t[:,12],lw=2,ls='--',label='evaporation '+lab)
    ax[0,1].plot(t[:,0],t[:,4]-t[0,4],lw=2,label='vapor '+lab)
    ax[0,1].plot(t[:,0],t[:,5]-t[0,5],lw=2,ls='--',label='liquid '+lab)
ax[0,0].set(title='Gross local moisture adjustment after transport',xlabel='Physical seconds',ylabel='kg per m depth');ax[0,0].legend(fontsize=8);ax[0,0].grid(alpha=.2)
ax[0,1].set(title='Domain-integrated phase changes (water conserved)',xlabel='Physical seconds',ylabel='Change [kg/m depth]');ax[0,1].legend(fontsize=8);ax[0,1].grid(alpha=.2)
r=runs[-1];ph0=z[r['key']+'_initial_phase'];ph1=z[r['key']+'_end_phase'];vmax=max(ph0[...,2].max(),ph1[...,2].max())
im=ax[1,0].imshow(ph0[...,2]*1000,origin='lower',extent=[0,3.2,0,1.6],vmin=0,vmax=vmax*1000,cmap='Blues',aspect='equal');ax[1,0].set(title='Initial retained liquid (pressure matched)',xlabel='x km',ylabel='z km')
im=ax[1,1].imshow(ph1[...,2]*1000,origin='lower',extent=[0,3.2,0,1.6],vmin=0,vmax=vmax*1000,cmap='Blues',aspect='equal');ax[1,1].set(title='After 14.4 s actual coupled flow',xlabel='x km',ylabel='z km')
fig.colorbar(im,ax=ax[1,:],label='liquid g/m³',shrink=.8)
fig.suptitle('LIVS WORLD126 | retained-condensate moist gas transport (equilibrium candidate)',fontsize=14,fontweight='bold')
fig.savefig(P/'LIVS-WORLD126-moist-flow.png',dpi=155)
