import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
P=Path(__file__).resolve().parent.parent;O=P/'w129-route';r=json.load(open(O/'search.json'));a=json.load(open(O/'audit.json'))['audit'];n=json.load(open(P/'w123-terrain/pilot-network.json'));p=next(p for p in n['pilots'] if p['hub_id']=='N21-U05')
fig,axs=plt.subplots(1,2,figsize=(14,6),gridspec_kw={'width_ratios':[1.25,1]});ax=axs[0]
ns=[v for v in p['nodes'] if v['id'].startswith('G_') and v['valid_land_territory_catchment']];x=np.array([v['x_m'] for v in ns]);y=np.array([v['y_m'] for v in ns]);z=np.array([v['z_Hstrict_m'] for v in ns]);cont=ax.tricontourf(x,y,z,levels=14,cmap='terrain',alpha=.65);fig.colorbar(cont,ax=ax,label='Synthetic terrain z (m)',shrink=.8)
for rr,aa in zip(r['routes'],a):
 q=np.array(rr['path']);cl='#087f5b' if aa['accepted'] else '#a63d40';ax.plot(q[:,0],q[:,1],'-' if aa['accepted'] else '--',lw=2,color=cl,label=('Conditional pass' if aa['accepted'] else 'Rejected')+': '+rr['end']);ax.scatter(q[[0,-1],0],q[[0,-1],1],c=cl,s=30)
 for j in [0,-1]:ax.annotate(rr['start'] if j==0 else rr['end'],q[j,:2],xytext=(4,5),textcoords='offset points',fontsize=8)
ax.set(xlim=(-600,600),ylim=(-600,600),xlabel='East (m)',ylabel='North (m)',aspect='equal',title='Contour search (20m raster)');ax.legend(loc='lower left',fontsize=8)
v=json.load(open(O/'verification.json'));ax=axs[1];lab=['Original no-path','Recovered','Remaining'];val=[37,v['recovered'],v['after']];bars=ax.bar(lab,val,color=['#52576b','#087f5b','#a63d40']);ax.bar_label(bars);ax.set(ylabel='Persons / day',ylim=(0,42),title='Geometric path existence only');ax.text(.40,.92,'2 other paths rejected\n(turn / footprint conflicts)\nNo added powered devices',transform=ax.transAxes,va='top',fontsize=10);fig.suptitle('WORLD129 | N21 step-free contour candidates',fontsize=16);fig.tight_layout();fig.savefig(O/'LIVS-WORLD129-route.png',dpi=150)
