#!/usr/bin/env python3
import sys,json,pathlib,numpy as np,matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
P=pathlib.Path(__file__).resolve().parent;W,H=3000,1500
D=np.fromfile(sys.argv[1],np.int16).reshape(H,W);E=np.fromfile(sys.argv[2],np.int16).reshape(H,W);F=np.fromfile(sys.argv[3],np.int16).reshape(H,W);land=np.load(sys.argv[4])['landmask'];j=json.load(open(P/'F-review.json'));by={g['group']:g['sites'] for g in j['groups']}
terrain=plt.get_cmap('terrain').copy();terrain.set_bad('#c9d9e4');delta=plt.get_cmap('RdBu_r').copy();delta.set_bad('#c9d9e4')
# Render direct equal-area native cells with downsample only for visual. Height values unchanged.
fig,axs=plt.subplots(2,2,figsize=(14,8.9))
for ax,name,a,ism in [(axs[0,0],'D original',D,False),(axs[0,1],'E regional inserts (comparison)',E,False),(axs[1,0],'F continuous global terrain',F,False),(axs[1,1],'F − D (m)',F.astype(int)-D.astype(int),True)]:
 m=np.ma.array(a,mask=~land)
 im=ax.imshow(m[::2,::2],extent=(-180,180,-1,1),aspect=100,interpolation='nearest',cmap=delta if ism else terrain,norm=TwoSlopeNorm(vcenter=0,vmin=-3000,vmax=3000) if ism else None,vmin=None if ism else 0,vmax=None if ism else 4500)
 lat=np.arange(-60,61,30);ax.set_yticks(np.sin(np.radians(lat)),[f'{x}°' for x in lat]);ax.set_xticks(np.arange(-180,181,60));ax.set_title(name,fontsize=12);ax.grid(alpha=.12);fig.colorbar(im,ax=ax,shrink=.8,pad=.015,label='m')
fig.suptitle('WORLD116 | Global terrain architecture comparison',fontsize=17,y=.98)
fig.text(.5,.018,'Actual native height grids • Equal-area coordinates • Land/sea mask fixed • Colour scales clipped to show ordinary terrain, not peak height',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.035,1,.955));fig.savefig(P/'LIVS-WORLD116-global-F.png',dpi=145);plt.close(fig)
groups=list(by)
for page in range(3):
 gs=groups[4*page:4*(page+1)]
 fig,axs=plt.subplots(4,4,figsize=(17,12.5),squeeze=False)
 for k,g in enumerate(gs):
  ss=by[g];ids=np.array([s['native_cell_id'] for s in ss.values()]);rr,cc=np.divmod(ids,W);r0=max(0,rr.min()-40);r1=min(H,rr.max()+41);c0=max(0,cc.min()-40);c1=min(W,cc.max()+41);S=np.s_[r0:r1,c0:c1];m=land[S];d=D[S];e=E[S];f=F[S];diff=f.astype(int)-d;vmax=max(100,float(np.percentile(np.r_[d[m],e[m],f[m]],99.5)));ds=max(100,np.max(abs(diff[m])))
  for i,(ax,name,a) in enumerate(zip(axs[k],['D original','E local','F global','F−D (m)'],[d,e,f,diff])):
   im=ax.imshow(np.ma.array(a,mask=~m),aspect='auto',interpolation='nearest',cmap=terrain if i<3 else delta,vmin=0 if i<3 else -ds,vmax=vmax if i<3 else ds)
   for role,s in ss.items():
    r,c=divmod(s['native_cell_id'],W);letter={'coastal':'C','highland':'H','interior':'I','opposite_coastal':'O'}[role];ax.scatter(c-c0,r-r0,s=28,facecolors='white',edgecolors='black',linewidths=.7);ax.text(c-c0+3,r-r0-3,letter,fontsize=7,bbox=dict(facecolor='white',alpha=.75,pad=.12,edgecolor='none'))
   ax.set_title(g+' | '+name,fontsize=9);ax.set_xticks([]);ax.set_yticks([]);fig.colorbar(im,ax=ax,shrink=.72,pad=.01,format='%.0f')
 fig.suptitle(f'WORLD116 | Fixed motif context: D, E, F — {page+1}/3',fontsize=15,y=.995)
 fig.text(.5,.01,'C coast motif • H highland • I interior • O opposite coast | same cell IDs; coast/land topology unchanged',ha='center',fontsize=9)
 fig.tight_layout(rect=(0,.025,1,.98));fig.savefig(P/f'LIVS-WORLD116-regions-F-{page+1}.png',dpi=125);plt.close(fig)
