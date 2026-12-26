import json, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
p=Path('w126-utilities');d=json.load(open(p/'utility-scenarios.json'))
fig,ax=plt.subplots(2,3,figsize=(15,8),gridspec_kw={'height_ratios':[1.2,1]})
colors={'normal':'#247ba0','power-source-outage':'#b34b4b','water-source-outage':'#4ca58a','constrained':'#7b659e','trunk-isolation':'#d58a31'}
for i,(hid,N) in enumerate(d['network'].items()):
 a=ax[0,i]
 for z in N['segments']:
  q=z['points_xyz_m'];a.plot([x[0] for x in q],[x[1] for x in q],color='#698b99',linewidth=.5+z['electrical_capacity_kw']/100)
 for group,c,m in [('facility','#243b53','s'),('terminal','#dc8247','^')]:
  points={}
  for z in N['segments']:
   points[z['from_node']]=z['points_xyz_m'][0];points[z['to_node']]=z['points_xyz_m'][1]
  points[N['source_node']]=N['source_xyz_m']
  loc=[points[l['node_id']] for l in N['loads'] if l['kind']==group]
  if loc:a.scatter([x[0] for x in loc],[x[1] for x in loc],c=c,marker=m,label=group,s=25)
 a.scatter(N['source_xyz_m'][0],N['source_xyz_m'][1],s=65,marker='*',c='#e1ba43',edgecolors='black',label='candidate source')
 a.set_aspect('equal');a.grid(alpha=.15);a.set_title(f"{hid}\n{len(N['segments'])} segments; {N['base_connected_kw']:.1f}+{N['station_equipment_kw']:.1f} kW");a.set_xlabel('east (m)');a.set_ylabel('north (m)')
 a=ax[1,i]
 for sc in d['scenarios']:
  if sc['scenario_id'] not in colors:continue
  h=next(r for r in sc['hubs'] if r['hub_id']==hid)
  a.step([x['start_min']/60 for x in h['slots']],[x['power_source_draw_kw'] for x in h['slots']],where='post',label=sc['scenario_id'],color=colors[sc['scenario_id']],lw=1.7)
 a.set_xlim(0,24);a.set_xlabel('world hour');a.set_ylabel('candidate source kW');a.grid(alpha=.2)
ax[0,0].legend(fontsize=8);ax[1,0].legend(fontsize=8)
fig.suptitle('LIVS WORLD126 | Conditional utility connection and timed power gates\n100 m synthetic terrain nodes, external supply and geometry unverified',fontsize=16)
fig.tight_layout();fig.savefig(p/'LIVS-WORLD126-utility-network.png',dpi=140)
