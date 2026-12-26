from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
P=Path(__file__).resolve().parent;R=P.parent
a=json.load(open(R/'w126-access/station-network.json')); b=json.load(open(P/'station-network.json'))
fig,axs=plt.subplots(2,2,figsize=(13,9),layout='constrained')
for x,ax,title in [(a,axs[0,0],'W126: 2-person queues'),(b,axs[0,1],'W127: screened expanded queues')]:
 p=next(p for p in x['pilots'] if p['hub_id']=='N18-U04' and p['terrain']=='Hstrict');st=next(t for t in p['terminal_nodes'] if t['node_id']=='G_-400_+000');origin=np.mean(st['common_circulation_polygon_xy_m'],axis=0)
 for d in st['docks']:
  colors=dict(common_circulation='#d4d6d5',transfer_arm='#e9e8e4',dock='#85c2c8',queue='#f7bb72')
  for k,q in d['polygons_xy_m'].items():
   ax.add_patch(Polygon(np.array(q)-origin,fc=colors[k],ec='#253b43',lw=1.4))
  q=np.array(d['polygons_xy_m']['queue']).mean(axis=0)-origin;ax.text(*q, f"{d['queue_capacity_persons']}\n{d['queue_area_m2']:.1f} m²",ha='center',va='center',fontsize=9,fontweight='bold')
  e=next(e for e in p['added_edges'] if e['id']==d['lift_edge_id']);pts=np.array(e['points_xyz_m']); i=0 if e['from']==d['dock_node_id'] else 1
  v=pts[i,:2]-origin;u=v/np.linalg.norm(v);n=np.array([-u[1],u[0]]);ax.add_patch(Polygon([v-1.1*u-.8*n,v+1.1*u-.8*n,v+1.1*u+.8*n,v-1.1*u+.8*n],fc='#146a7c',ec='white'))
  em=e['parameters']['emergency_egress'];q=np.array(em['points_xyz_m']);near=q[0,:2] if i==0 else q[-1,:2]
  ax.plot([v[0],near[0]-origin[0]],[v[1],near[1]-origin[1]],ls='--',color='#b6513d',lw=2)
  ax.plot([near[0]-origin[0],near[0]-origin[0]+5*u[0]],[near[1]-origin[1],near[1]-origin[1]+5*u[1]],ls='--',color='#b6513d',lw=2)
 ax.set_aspect('equal');ax.set(xlim=(-10,13),ylim=(-10,13),title=title,xlabel='East of shared node (m)',ylabel='North (m)');ax.grid(alpha=.16)
 ax.text(.02,.02,'Amber: reserved queue / teal: docking\nDashes: inherited stair corridor',transform=ax.transAxes,fontsize=9,bbox=dict(fc='white',ec='none'))
r=[r for r in b['w127']['rows'] if r['terrain']=='Hstrict']; hubs=sorted(set(z['hub'] for z in r));xx=np.arange(len(hubs));v0=[sum(z['slots_before'] for z in r if z['hub']==h) for h in hubs];v1=[sum(z['slots_after'] for z in r if z['hub']==h) for h in hubs];ax=axs[1,0]
ax.bar(xx-.18,v0,.36,color='#9ba8ad',label='W126');ax.bar(xx+.18,v1,.36,color='#3d8e98',label='W127')
for i,v in enumerate(v1):ax.text(i+.18,v+4,str(v),ha='center')
ax.set(xticks=xx,xticklabels=hubs,ylabel='Nominal reserved slots',title='All 60 Hstrict docks preserved');ax.legend()
# Headway vs effective boarding capacity, all connected devices. Queue cap limits per direction if no access during board.
ax=axs[1,1]
for x,name,col,mark in [(a,'W126, 25s dwell','#9ba8ad','o'),(b,'W127, 25s dwell','#3d8e98','s'),(json.load(open(P/'dwell35.json')),'W127, 35s dwell','#bd7644','^')]:
 xs=[];ys=[]
 for p in x['pilots']:
  if p['terrain']!='Hstrict':continue
  ds={d['dock_node_id']:d['queue_capacity_persons'] for st in p['terminal_nodes'] for d in st['docks']}
  for e in p['added_edges']:
   if e['kind']!='inclined_lift':continue
   hd=e['cycle']['headway_seconds_per_direction'];qs=ds[e['from']]+ds[e['to']]
   xs.append(hd/60);ys.append(qs*3600/hd)
 ax.scatter(xs,ys,color=col,label=name,marker=mark,s=23,alpha=.65)
ax.set(xlabel='One-direction headway (minutes)',ylabel='Queue-limited 2-way boardings/hour',title='Nominal theoretical capacity, not measured service');ax.grid(alpha=.15);ax.legend(loc='upper right',fontsize=9)
fig.suptitle('LIVS WORLD127 | Station geometry / conditional operating capacity',fontsize=16,fontweight='bold')
fig.savefig(P/'LIVS-WORLD127-station.png',dpi=170)
