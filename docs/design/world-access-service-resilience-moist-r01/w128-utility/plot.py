import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,json
from pathlib import Path
P=Path('w128-utility')
base,alt=[json.load(open(P/n/'utility-scenarios.json')) for n in ['combined','clinic-reserve']]
rows=[next(s['hubs'] for s in d['scenarios'] if s['scenario_id']=='water-source-outage') for d in [base,alt]]
fig,axs=plt.subplots(2,2,figsize=(13,8),layout='constrained')
for i,hub in enumerate(['N18-U04','N21-U05']):
 a,b=[next(x for x in xx if x['hub_id']==hub) for xx in rows]
 for r,color,label in [(a,'#64748b','Reactive reserve OFF'),(b,'#167c80','Clinic reserve ON')]:
  t=np.array([0]+[s['end_min'] for s in r['slots']])/60
  water=[r['water_initial_l']]+[s['water_storage_end_l'] for s in r['slots']]
  axs[i,0].step(t,water,where='post',label=label,color=color,lw=2)
 axs[i,0].step([s['start_min']/60 for s in b['slots']],[s['clinic_future_reserve_target_l'] for s in b['slots']],where='post',color='#da7b20',ls='--',label='Future clinic water target')
 axs[i,0].axvspan(8,17,color='#f59e0b',alpha=.10)
 axs[i,0].set(xlim=(0,24),ylim=(0,b['water_storage_capacity_l']*1.08),xticks=np.arange(0,25,4),xlabel='World hour',ylabel='Tank water (L)',title=f'{hub} | existing water storage')
 axs[i,0].grid(alpha=.2)
 axs[i,0].legend(fontsize=9,loc='upper center')
 roles={x['id']:x['role'] for x in base['network'][hub]['loads']}
 cats=['CLINIC','SCHOOL','SHOP','WORK']
 mins=lambda r,c:sum(y-x for f in r['facilities'] if roles[f['facility_id']]==c for x,y in f['utility_windows_min'])
 va=np.array([mins(a,c) for c in cats]);vb=np.array([mins(b,c) for c in cats]);delta=vb-va
 axs[i,1].barh(np.arange(4),delta,color=['#167c80' if x>=0 else '#bb5548' for x in delta],height=.57)
 axs[i,1].axvline(0,color='#4b5563',lw=.8)
 for j,d in enumerate(delta):
  axs[i,1].annotate(f'{d:+d} min  ({va[j]} → {vb[j]})',(max(d,0),j),xytext=(5,0),textcoords='offset points',ha='left',va='center',fontsize=10)
 axs[i,1].set(yticks=np.arange(4),yticklabels=cats,xlabel='Utility available facility-minutes: ON minus OFF',title='Trade-off under same source and tank capacities',xlim=(-100,1350));axs[i,1].invert_yaxis();axs[i,1].grid(axis='x',alpha=.2)
fig.suptitle('WORLD128 | Water-source interruption 08:00–17:00\nReactive clinic reserve: all clinic utility windows retained, some other services deferred',fontsize=17,fontweight='medium')
fig.savefig(P/'LIVS-WORLD128-water-reserve.png',dpi=155,bbox_inches='tight')
