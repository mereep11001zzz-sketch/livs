from pathlib import Path
import json,math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon
import numpy as np
P=Path(__file__).resolve().parent;d=json.load(open(P/'facility-candidates.json'));T=json.load(open(P.parent/'w123-terrain/pilot-network.json'));A=json.load(open(P.parent/'w124-access/network-candidate.json'))
colors={'WORK':'#7b96ca','SCHOOL':'#e4b660','SHOP':'#81c7a7','CLINIC':'#db8d9c'}
fig,axs=plt.subplots(1,2,figsize=(13,7))
for ax,hub in zip(axs,['N18-U04','N21-U05']):
 p=next(r for r in T['pilots'] if r['hub_id']==hub); n={q['id']:q for q in p['nodes']}
 for e in p['edges']:
  if e['geometry_class']!='district':continue
  q,r=n[e['from']],n[e['to']];ax.plot([q['x_m'],r['x_m']],[q['y_m'],r['y_m']],color='#c6c6c6' if e['walk_ok'] else '#efaaa5',lw=.55,alpha=.7)
 for e in next(q['added_edges'] for q in A['pilots'] if q['hub_id']==hub and q['terrain']=='Hstrict'):
  if e.get('geometry_pass'):
   a=np.array(e['points_xyz_m']);ax.plot(a[:,0],a[:,1],lw=1.65,color='#6752a1' if e['kind']=='ramp' else '#666666',alpha=.95,zorder=2)
 for rr in p['residential']:
  a=n[rr];ax.scatter(a['x_m'],a['y_m'],c='#265888',s=55,marker='s');ax.annotate(rr,(a['x_m'],a['y_m']),xytext=(4,-13),textcoords='offset points',fontsize=8)
 for r in d['facilities']:
  if r['hub_id']!=hub:continue
  q=n[r['node_id']]; xx,yy=q['x_m'],q['y_m']; color=colors[r['role']]
  if r['pass']:
   s=r['placement'];ax.add_patch(Polygon(s['polygon_m'],fc=color,ec='#262626',lw=.8,alpha=.9,zorder=3));ax.plot([xx,s['entry_xy_m'][0]],[yy,s['entry_xy_m'][1]],color='#303030',lw=1.1)
   a=s['center_xy_m'];ax.annotate(r['role'][0]+str(r['conditional_capacity']['concurrent']),a,xytext=(0,8),textcoords='offset points',fontsize=7,ha='center',weight='bold')
  else:
   ax.scatter(xx,yy,marker='x',c='#b52121',s=75,zorder=4);ax.annotate('WORK blocked',(xx,yy),xytext=(0,10),textcoords='offset points',fontsize=7,ha='center',c='#b52121')
 ax.set(aspect='equal',xlim=(-630,630),ylim=(-630,630),xlabel='Local east (m)',ylabel='Local north (m)',title=hub+' | '+('10/11 sites' if hub=='N18-U04' else '5/6 sites'))
 ax.set_xticks(np.arange(-600,601,200));ax.set_yticks(np.arange(-600,601,200))
fig.suptitle('WORLD124 | Combined facility pad and selected path reservation',fontsize=15,weight='bold')
from matplotlib.lines import Line2D
handles=[Rectangle((0,0),1,1,color=v,label=k) for k,v in colors.items()]+[Line2D([0],[0],color='#6752a1',lw=2,label='Ramp'),Line2D([0],[0],color='#666666',lw=2,label='Stairs'),Line2D([0],[0],marker='x',color='#b52121',label='Failed site',lw=0)]
fig.legend(handles=handles,loc='lower center',ncol=7,fontsize=9)
fig.text(.5,.055,'100 m district interpolation; geometry only. All ground, utility, staff, structure and title remain unverified.',ha='center',fontsize=9)
fig.tight_layout(rect=[0,.11,1,.91]);fig.savefig(P/'LIVS-WORLD124-site-plans.png',dpi=170);plt.close(fig)
fig,axs=plt.subplots(2,2,figsize=(14,9))
labels=['WORK@G_-400_+000','SCHOOL@G_+500_+400','SHOP@G_+200_+400','CLINIC@G_+400_+100']
for ax,fid in zip(axs.flat,labels):
 r=next(r for r in d['facilities'] if r['facility_id']==fid); l=r['layout'];L,W=l['length_m'],l['width_m']
 ax.add_patch(Rectangle((-L/2,-W/2),L,W,fc='#9f9f9f',ec='black',lw=1.1))
 for q in l['rooms']:
  x,y,w,z=q['x_m'],q['y_m'],q['w_m'],q['d_m']
  c='#f4f3eb' if q['name']=='spine' else (colors[r['role']] if q['slots'] else '#cbd1d6')
  ax.add_patch(Rectangle((x,y),w,z,fc=c,ec='white',lw=1))
  if q['name']=='spine': continue
  ax.text(x+w/2,y+z/2,q['name'].replace(' ','\n').replace('/','/\n'),ha='center',va='center',fontsize=5.7,rotation=0 if w>=5 else 90,clip_on=True)
  sp=next(q for q in l['rooms'] if q['name']=='spine');yy=y+z if y<sp['y_m'] else y
  # clear door interval shown as green stroke, source room door min width .9
  ax.plot([x+w/2-.45,x+w/2+.45],[yy,yy],color='#249365',lw=2.0)
 sp=next(q for q in l['rooms'] if q['name']=='spine');sy=sp['y_m']+1
 for xx in [-L/2,L/2]: ax.plot([xx,xx],[sy-.6,sy+.6],color='#249365',lw=2.5)
 ax.plot([-L/2,-L/2+5],[-W/2-1.5,-W/2-1.5],color='#333',lw=2);ax.text(-L/2+2.5,-W/2-2.2,'5 m',ha='center',va='top',fontsize=7)
 ax.set(aspect='equal',xlim=(-L/2-1,L/2+1),ylim=(-W/2-3,W/2+1),title=f"{r['hub_id']} {r['role']}  {L:.1f} × {W:.1f} m  |  slots {r['concurrent']}, gate {r['persons_h']}/h")
 ax.set_xlabel('Length (m)',fontsize=8)
 ax.tick_params(labelsize=7)
fig.suptitle('WORLD124 | Single-floor physical role layout candidates',fontsize=15,weight='bold');fig.text(.5,.03,'Green: 0.9 m room door / 1.2 m end entry. 2 m circulation spine. Equipment and staff are planning minima; fit and construction not certified.',ha='center',fontsize=9)
fig.tight_layout(rect=[0,.07,1,.94]);fig.savefig(P/'LIVS-WORLD124-facility-plans.png',dpi=170)
