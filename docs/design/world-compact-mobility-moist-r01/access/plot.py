from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
P=Path(__file__).resolve().parent.parent;N={p['hub_id']:p for p in json.loads((P/'w123-terrain/pilot-network.json').read_text())['pilots']};A=json.loads((P/'w125-access/compact-network.json').read_text());PR=json.loads((P/'w125-access/conflict-pruned-network.json').read_text());PZ={p['hub_id']:p for p in PR['pilots'] if p['terrain']=='Hstrict'}
fixed={(r['phase'],r['hub_id']):r['stepfree']['reachable'] for r in json.loads((P/'w125-access/fixed-assignment-audit.json').read_text())['rows'] if r['terrain']=='Hstrict'};q={p['hub_id']:p for p in A['pilots'] if p['terrain']=='Hstrict'};ss={p['hub_id']:p for p in A['summary']if p['terrain']=='Hstrict'};ps={p['hub_id']:p for p in PR['summary']if p['terrain']=='Hstrict'}
fig,axes=plt.subplots(2,2,figsize=(13,10),layout='constrained')
for ax,h,name in zip(axes.flat[:3],['N18-U04','N21-U05','N25-U02'],['Mvari / DR Congo reference','Arveria / USA reference','Kernaya / Peru reference']):
 p=N[h];nodes={n['id']:n for n in p['nodes']};grid=[n for n in p['nodes']if n['role']not in ('ALT','ALT_ROUTE')]
 X=np.array([n['x_m']for n in grid]);Y=np.array([n['y_m']for n in grid]);Z=np.array([n['z_Hstrict_m']for n in grid]);f=ax.tricontourf(X,Y,Z,12,alpha=.45,cmap='terrain');fig.colorbar(f,ax=ax,shrink=.7,label='synthetic elevation (m)')
 for e in p['edges']:
  if e['geometry_class']!='district':continue
  a,b=nodes[e['from']],nodes[e['to']];ax.plot([a['x_m'],b['x_m']],[a['y_m'],b['y_m']],color='#9da7a0',lw=.5)
 retained={e['id']for e in PZ[h]['added_edges']}
 for e in q[h]['added_edges']:
  pts=np.array(e['points_xyz_m']);color='#087f8c' if e['kind']=='inclined_lift' else '#e99138';style='-' if e['id'] in retained else '--';ax.plot(pts[:,0],pts[:,1],color=color,lw=2,ls=style)
  if e['kind']=='inclined_lift':ax.scatter(pts[[0,-1],0],pts[[0,-1],1],s=12,color=color)
 for n in grid:
  if n['role']!='GRID':ax.text(n['x_m']+5,n['y_m']+5,n['id'],fontsize=6,bbox={'facecolor':'white','alpha':.7,'edgecolor':'none','pad':1})
 ax.set(aspect='equal',xlabel='east m',ylabel='north m',title=f"{h} | {name}\n{ss[h]['compact_additions']} additions; strict {len(PZ[h]['added_edges'])}")
axes[0,0].legend(handles=[Line2D([0],[0],color='#087f8c',label='inclined lift'),Line2D([0],[0],color='#e99138',label='short ramp'),Line2D([0],[0],color='#444',ls='--',label='removed in conflict sensitivity')],fontsize=7,loc='lower right')
ax=axes[1,1];hs=['N18-U04','N21-U05','N25-U02'];x=np.arange(3);w=.18
for i,(label,vals,color) in enumerate([('W123 role-union',[ss[h]['stepfree']['W123']for h in hs],'#afb7bd'),('W124',[fixed['W124',h]for h in hs],'#718da5'),('W125 compact',[fixed['W125compact',h]for h in hs],'#087f8c'),('W125 conflict-pruned',[fixed['W125conflictpruned',h]for h in hs],'#e99138')]):
 bb=ax.bar(x+(i-1.5)*w,vals,width=w,label=label,color=color)
 ax.bar_label(bb,fontsize=8,padding=2)
ax.set(xticks=x,xticklabels=['N18','N21','N25'],ylabel='Reachable scheduled people (geometry proxy)',title='Hstrict step-free geometry, fixed destinations');ax.set_ylim(0,1050);ax.legend(fontsize=8,loc='upper left');ax.grid(axis='y',alpha=.25)
fig.suptitle('WORLD125 | Compact access compared with long ramps\nLift corridors and short ramps are synthetic geometry hypotheses; not engineering or operation approval',fontsize=15,weight='bold')
fig.savefig(P/'w125-access/LIVS-WORLD125-compact.png',dpi=150,bbox_inches='tight')
