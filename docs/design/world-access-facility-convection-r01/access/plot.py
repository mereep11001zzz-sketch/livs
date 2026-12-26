import json,pathlib,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
P=pathlib.Path(__file__).resolve().parent.parent;n={p['hub_id']:p for p in json.loads((P/'w123-terrain/pilot-network.json').read_text())['pilots']};a=json.loads((P/'w124-access/network-candidate.json').read_text());d={p['hub_id']:p for p in a['pilots'] if p['terrain']=='Hstrict'}
fig,ax=plt.subplots(2,2,figsize=(13,10),layout='constrained',gridspec_kw={'height_ratios':[1.7,1]})
for c,(h,color,name) in enumerate([('N18-U04','#cf7025','N18 | Mvari / DR Congo reference'),('N21-U05','#12807b','N21 | Arveria / USA reference')]):
 p=n[h];q=d[h];nn={v['id']:v for v in p['nodes']};k=ax[0,c];grid=[v for v in p['nodes'] if abs(v['x_m'])<=600.001 and abs(v['y_m'])<=600.001 and v['role'] not in ['ALT','ALT_ROUTE']]
 X=np.asarray([v['x_m'] for v in grid]);Y=np.asarray([v['y_m'] for v in grid]);Z=np.asarray([v['z_Hstrict_m']for v in grid]);f=k.tricontourf(X,Y,Z,12,cmap='terrain',alpha=.65);fig.colorbar(f,ax=k,shrink=.75,label='Interpolated height (m)')
 for e in p['edges']:
  if e['geometry_class']!='district':continue
  u,v=nn[e['from']],nn[e['to']];k.plot([u['x_m'],v['x_m']],[u['y_m'],v['y_m']],color='#354a4e' if e['walk_ok'] else '#9e9e9e',lw=.45,alpha=.55)
 for e in q['added_edges']:
  pts=np.asarray(e['points_xyz_m']);k.plot(pts[:,0],pts[:,1],color=color,lw=1.7)
 for u in grid:
  if u['role']!='GRID':
   k.scatter(u['x_m'],u['y_m'],s=20,color='#0e2733',marker='o');k.text(u['x_m']+8,u['y_m']+8,u['id'],fontsize=7,weight='bold',bbox=dict(facecolor='white',alpha=.65,pad=1,edgecolor='none'))
 k.set_aspect('equal');k.set(xlabel='Local east (m)',ylabel='Local north (m)',title=name+'\n'+str(len(q['added_edges']))+' retained '+('stair' if c==0 else 'ramp')+' corridors (Hstrict)')
 k.legend(handles=[Line2D([0],[0],color='#354a4e',label='Original walking proxy'),Line2D([0],[0],color='#aaa',label='Original blocked'),Line2D([0],[0],color=color,label='New geometry-only candidate')],loc='lower right',fontsize=7,frameon=True)
 e=max(q['added_edges'],key=lambda e:e['length_m']);pts=np.asarray(e['points_xyz_m']);dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts[:,:2],axis=0),axis=1))];j=ax[1,c];j.plot(dist,pts[:,2]-pts[0,2],color=color,lw=2);j.scatter(dist,pts[:,2]-pts[0,2],s=4,color=color);j.grid(alpha=.25);j.set(xlabel='Horizontal route length (m)',ylabel='Height relative to start (m)',title=f"{e['kind'].capitalize()} {e['source_edge_id']} | 3D {e['length_m']:.1f}m\ncut {e['max_cut_m']:.2f}m; fill {e['max_fill_m']:.2f}m (proxy only)")
 if c==0:
  text=f"{e['parameters']['step_count']} risers ×{e['parameters']['riser_m']:.3f}m; tread {e['parameters']['tread_m']}m"
 else:text=f"{e['parameters']['run_count']} runs + landings; max grade {e['parameters']['max_running_grade_pct']:.1f}%"
 j.text(.02,.96,text,transform=j.transAxes,va='top',fontsize=9,bbox=dict(facecolor='white',alpha=.8,edgecolor='none'))
fig.suptitle('WORLD124 | Candidate engineered pedestrian geometry\nSynthetic 100m terrain interpolation; no construction, safety or capacity approval',weight='bold',fontsize=15)
fig.savefig(P/'w124-access/LIVS-WORLD124-access.png',dpi=150,bbox_inches='tight')
