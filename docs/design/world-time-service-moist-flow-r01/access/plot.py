from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
P=Path(__file__).resolve().parent
x=json.load(open(P/'station-network.json'))
p=max((p for p in x['pilots'] if p['terrain']=='Hstrict'),key=lambda p:max([len(t['docks']) for t in p['terminal_nodes']]or[0])); t=max(p['terminal_nodes'],key=lambda t:len(t['docks']))
o=np.mean(t['common_circulation_polygon_xy_m'],axis=0)
fig,(ax,b)=plt.subplots(1,2,figsize=(12,5.7),layout='constrained')
colors=dict(common_circulation='#cbcfd2',transfer_arm='#e6e5e0',dock='#67b7be',queue='#f7bf72')
for d in t['docks']:
 for k,poly in d['polygons_xy_m'].items():
  ax.add_patch(Polygon(np.array(poly)-o,fc=colors[k],ec='#253b43',alpha=.8,lw=1.4))
 e=next(e for e in p['added_edges'] if e['id']==d['lift_edge_id']); pts=np.array(e['points_xyz_m']); i=0 if e['from']==d['dock_node_id'] else 1
 v=pts[i,:2]-o;u=v/np.linalg.norm(v);n=np.array([-u[1],u[0]]);a=v-1.1*u;c=v+1.1*u
 ax.add_patch(Polygon([a-.8*n,c-.8*n,c+.8*n,a+.8*n],fc='#146a7c',ec='white'))
 ax.plot([v[0],(v+5*u)[0]],[v[1],(v+5*u)[1]],color='#146a7c',lw=4)
 q=np.array(d['polygons_xy_m']['queue']).mean(axis=0)-o;ax.text(*q,'2',ha='center',va='center',fontsize=11,fontweight='bold')
 em=e['parameters']['emergency_egress'];q=np.array(em['points_xyz_m']);near=q[0,:2] if i==0 else q[-1,:2]
 ax.plot([v[0],near[0]-o[0]],[v[1],near[1]-o[1]],ls='--',color='#b6513d',lw=2)
 ax.plot([near[0]-o[0],near[0]-o[0]+5*u[0]],[near[1]-o[1],near[1]-o[1]+5*u[1]],ls='--',color='#b6513d',lw=2)
ax.set(xlim=(-12,12),ylim=(-12,12),aspect='equal',xlabel='Local east (m)',ylabel='Local north (m)',title=f"{p['hub_id']} / {t['node_id']} — actual candidate plan")
ax.grid(alpha=.16);ax.text(.03,.03,'Blue: 2.2 × 1.6 m cabin\nAmber: 3 m² queue (2 slots)\nGray: 2.4 × 2.4 m common core\nDashes: candidate emergency stair',transform=ax.transAxes,fontsize=8,bbox=dict(fc='white',alpha=.95,ec='none'))
audit=json.load(open(P/'audit.json'));a=[r for r in audit if r['file'] in ['pruned-1.5.json','station-network.json','unpruned-3.0.json']]
names=['1.5 m strict','3 m pruned','3 m unpruned']; vals=[r['totals']['Hstrict']['lifts'] for r in a];reach=[r['totals']['Hstrict']['stepfree'] for r in a]
b.bar(names[:len(vals)],vals,color=['#c06f67','#458f94','#779eb2'][:len(vals)]);b.set_ylabel('Geometry candidate lifts');b.set_ylim(0,40);b.set_title('Conditional formation sensitivity')
for i,(v,r) in enumerate(zip(vals,reach)):b.text(i,v+1,f'{v} lifts\n{r:,} fixed step-free reach',ha='center',fontsize=9)
b.tick_params(axis='x',rotation=8)
fig.suptitle('LIVS WORLD126 — shared terminals, not an engineering approval',fontsize=14,fontweight='bold')
fig.savefig(P/'LIVS-WORLD126-station.png',dpi=180)
