import json,numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
P=Path(__file__).resolve().parent
d=json.load(open(P/'diagnosis.json'));old=json.load(open(P.parent/'w123-terrain/pilot-network.json'))
fig,axes=plt.subplots(1,3,figsize=(13,4.4),layout='constrained')
for ax,r in zip(axes,d['results']):
 h=r['hub_id'];p=next(x for x in old['pilots'] if x['hub_id']==h);nodes={n['id']:n for n in p['nodes'] if not n['id'].startswith('ALT')}
 ns=[n for n in nodes.values() if abs(n['x_m'])<=600.01 and abs(n['y_m'])<=600.01]
 z=np.array([(n['x_m'],n['y_m'],n['z_Hstrict_m']) for n in ns])
 ax.tricontourf(z[:,0],z[:,1],z[:,2],levels=20,cmap='terrain',alpha=.5)
 for e in p['edges']:
  if e['from'] in nodes and e['to'] in nodes and e['geometry_class']=='district':
   a,b=nodes[e['from']],nodes[e['to']];ax.plot([a['x_m'],b['x_m']],[a['y_m'],b['y_m']],c='#79838b',lw=.6,alpha=.5)
 for e in r['accepted']:
  q=np.array(e['points_xyz_m']);ax.plot(q[:,0],q[:,1],color='#1558b7',lw=3,marker='o',markersize=4)
 for name in set(q['dest'] for q in r['before']):
  n=nodes[name];ax.scatter(n['x_m'],n['y_m'],color='#be412c',marker='s',s=45,zorder=5);ax.annotate(name,(n['x_m'],n['y_m']),fontsize=7)
 ax.set(xlim=(-600,600),ylim=(-600,600),aspect='equal',xlabel='east [m]',ylabel='north [m]',title=f"{h}: {sum(q['persons'] for q in r['before'])} → {sum(q['persons'] for q in r['after'])} no path")
fig.suptitle('WORLD128 | local contour corridors (blue), unmet destination nodes (red)\nConditional synthetic terrain and facility interfaces; no construction or safety certification')
fig.savefig(P/'LIVS-WORLD128-route.png',dpi=180)
