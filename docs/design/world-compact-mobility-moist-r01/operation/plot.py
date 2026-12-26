import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
P=Path(__file__).resolve().parent
a=json.load(open(P/'operation-summary.json'))['rows']; b=json.load(open(P/'pruned-operation-summary.json'))['rows']
def get(d,case,hub):return next(x for x in d if x['scenario']==case and x['hub_id']==hub)
f=plt.figure(figsize=(11.5,7.8),constrained_layout=True)
gs=f.add_gridspec(2,2, height_ratios=[1,1.05])
hubs=['N18-U04','N21-U05']
for j,h in enumerate(hubs):
 ax=f.add_subplot(gs[0,j]);x=np.array([25,50,75,100]);p=[get(a,'candidate_%dpct'%i if i!=100 else 'candidate_100pct_upper',h) for i in x]
 t=[get(a,'targeted_%dpct_upper'%i,h) for i in x]
 ax.plot(x,[r['conditional_open_sites'] for r in p],'o-',color='#376fa0',lw=2,label='Fixed proportional skill pool')
 ax.plot(x,[r['conditional_open_sites'] for r in t],'s-',color='#ad5a2d',lw=2,label='Targeted hypothetical skills')
 maxs=p[0]['count_geometry_eligible_with_positive_prior_capacity'];ax.axhline(maxs,color='#64748b',ls='--',label='Geometric eligibility')
 ax.set(title=h+' | staffed full-day sites',ylabel='Open sites (conditional)',xlabel='Local workers hypothetically available (%)',ylim=(-.5,maxs+1),xticks=x)
 ax.grid(axis='y',alpha=.2);ax.legend(fontsize=8,loc='lower right')
 for i,q in enumerate(t):ax.annotate(str(q['conditional_open_sites']),(x[i],q['conditional_open_sites']),xytext=(0,6),textcoords='offset points',ha='center',fontsize=9,color='#ad5a2d')
ax=f.add_subplot(gs[1,0]);x=np.arange(2);w=.34
local=[get(a,'candidate_75pct',h)['local_worker_count_exact'] for h in hubs]
need=[get(a,'candidate_75pct',h)['required_staff_slots_with_breaks'] for h in hubs]
p=ax.bar(x-w/2,local,width=w,color='#376fa0',label='All local-worker ceiling')
q=ax.bar(x+w/2,need,width=w,color='#ad5a2d',label='Full roster incl. break relief')
ax.bar_label(p,padding=3);ax.bar_label(q,padding=3);ax.set_xticks(x,hubs);ax.set_ylabel('Worker slots / people');ax.set_title('Full opening is resource constrained');ax.set_ylim(0,400);ax.legend(fontsize=8);ax.grid(axis='y',alpha=.2)
ax=f.add_subplot(gs[1,1])
loads=[get(a,'candidate_75pct',h)['lift_power_reserved_kw'] for h in hubs]
pruned=[get(b,'candidate_75pct',h)['lift_power_reserved_kw'] for h in hubs]
facility=[get(a,'candidate_75pct',h)['design_peak_kw_full']-loads[i] for i,h in enumerate(hubs)]
u=ax.bar(x-w/2,facility,w,color='#9b9f9b',label='Facility full design load');v=ax.bar(x-w/2,loads,w,bottom=facility,color='#568357',label='Original lift design reserve')
ax.bar(x+w/2,facility,w,color='#9b9f9b');q=ax.bar(x+w/2,pruned,w,bottom=facility,color='#a8bfa7',label='Conflict-pruned reserve')
for i,h in enumerate(hubs):
 ax.text(x[i]-w/2,facility[i]+loads[i]+8,f'{facility[i]+loads[i]:.1f}',ha='center',fontsize=9)
 ax.text(x[i]+w/2,facility[i]+pruned[i]+8,f'{facility[i]+pruned[i]:.1f}',ha='center',fontsize=9)
ax.set_title('Connected electrical design load');ax.set_ylabel('kW (sum of design limits)');ax.set_xticks(x,hubs);ax.set_ylim(0,720);ax.legend(fontsize=8,loc='upper right');ax.grid(axis='y',alpha=.2)
f.suptitle('WORLD125 | Operation is not proven by geometry\nConditional workforce, break coverage and electric-load sensitivities (not measured supply)',fontsize=14,fontweight='bold')
f.savefig(P/'LIVS-WORLD125-operation.png',dpi=150)
