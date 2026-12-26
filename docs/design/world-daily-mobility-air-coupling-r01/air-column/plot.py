from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
D=np.load(P/'traces.npz')
A=D['exchange_initial'];B=D['exchange_final']
r0=A[...,4]/A[...,0];r1=B[...,4]/B[...,0];w=B[...,2]/B[...,0];nz,nx=r0.shape;ext=[0,nx*.1,0,nz*.1]
fig,ax=plt.subplots(1,3,figsize=(14,4.6),layout='constrained')
m=ax[0].imshow(w,origin='lower',extent=ext,cmap='RdBu_r',vmin=-np.max(abs(w)),vmax=np.max(abs(w)),aspect='auto')
ax[0].axhline(nz*.05,color='k',ls='--',lw=1);fig.colorbar(m,ax=ax[0],label='Vertical gas speed (m/s)')
ax[0].set(title='Actual gas motion at t=5.4 s',xlabel='Horizontal distance (km)',ylabel='Height (km)')
d=r1-r0;m=ax[1].imshow(d,origin='lower',extent=ext,cmap='PuOr_r',vmin=-np.max(abs(d)),vmax=np.max(abs(d)),aspect='auto')
ax[1].axhline(nz*.05,color='k',ls='--',lw=1);fig.colorbar(m,ax=ax[1],label='Lower-region tag change')
ax[1].set(title='Material crosses fixed midpoint',xlabel='Horizontal distance (km)',ylabel='Height (km)')
for name,col in [('stable','#2867A3'),('neutral','#666666'),('unstable','#DF8B33')]:
 q=D['trajectory_'+name];ax[2].semilogy(q[:,0],q[:,1],label=name,color=col,lw=2)
ax[2].legend(frameon=False);ax[2].grid(alpha=.2);ax[2].set(title='Unresolved convective growth',xlabel='Time (s)',ylabel='RMS vertical gas velocity (m/s)')
ax[2].text(.04,.05,'All decay: numerical dissipation\nprevents convection acceptance.',transform=ax[2].transAxes,fontsize=9,bbox=dict(facecolor='white',alpha=.8,edgecolor='none'))
fig.suptitle('WORLD123 | actual dry gas conservation & unresolved stability dynamics',weight='bold',fontsize=13)
fig.savefig(P/'air-exchange-diagnostics.png',dpi=160,metadata={'Software':'LIVS WORLD123'})
