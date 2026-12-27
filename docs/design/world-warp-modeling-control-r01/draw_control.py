import numpy as np,json,pathlib,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
r=pathlib.Path(__file__).resolve().parent
data=json.loads((r/'geometry-result.json').read_text())
fig,axs=plt.subplots(1,3,figsize=(12,4.3),gridspec_kw={'width_ratios':[1,1,1.2]})
fig.patch.set_facecolor('#f5f7fa')
x=np.linspace(-80,80,1001); rr=np.sqrt(np.maximum(0,1-(x/80)**2))
for ax,ant,post,c,title in zip(axs[:2],[70,110],[110,70],['#287fba','#b34a63'],['A: posterior volume','B: anterior volume']):
 ax.fill_between(x,-ant*rr,post*rr,color=c,alpha=.28)
 ax.plot(x,-ant*rr,c=c,lw=2);ax.plot(x,post*rr,c=c,lw=2)
 ax.axhline(0,c='#555',lw=1,ls='--');ax.axvline(0,c='#aaa',lw=.7)
 center=(4/(3*np.pi))*(post-ant)
 ax.scatter([0],[center],c=c,s=80,zorder=5,marker='x',linewidth=3)
 ax.annotate(f'centroid {center:+.2f} mm',(0,center),xytext=(-75,center+32),arrowprops={'arrowstyle':'->','color':c},fontsize=9,color=c)
 ax.set_aspect('equal');ax.set(xlim=(-95,95),ylim=(-120,120),xlabel='Lateral (mm)',title=title);ax.set_yticks([-110,-70,0,70,110]);ax.grid(alpha=.12); 
axs[0].set_ylabel('Anterior (-) / Posterior (+) (mm)')
ax=axs[2]
xs=[]; mins=[]; maxs=[]
for k in [12,6,3,.1]:
 vals=[a['delta_mm'] for a in data['sweeps'] if abs(a['dx_mm']-k)<1e-9];xs.append(str(k));mins.append(min(vals));maxs.append(max(vals))
ax.axhline(data['analytic_centroid_gap_mm'],c='#555',ls='--',label='Analytic gap')
for i,(low,high) in enumerate(zip(mins,maxs)):
 ax.plot([i,i],[low,high],c='#316c85',lw=6,solid_capstyle='round');ax.scatter([i,i],[low,high],c='#316c85',s=25)
ax.set_xticks(range(4),xs);ax.set_xlabel('Warp ray sampling spacing (mm)');ax.set_ylabel('Centroid separation (mm)');ax.set_title('4 grid offsets each');ax.grid(alpha=.18);ax.legend(loc='lower right',fontsize=8)
fig.suptitle('LIVS original synthetic shape control | same width, depth, area; different shape',weight='bold',fontsize=13)
fig.text(.5,.015,'Synthetic sections only — NOT human proportions or a new body model. Warp CPU query; no GPU benchmark.',ha='center',fontsize=9,color='#455')
fig.tight_layout(rect=(0,.04,1,.91));fig.savefig(r/'shape-control.png',dpi=160)
