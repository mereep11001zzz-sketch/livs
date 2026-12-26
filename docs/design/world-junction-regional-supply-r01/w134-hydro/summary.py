import csv, numpy as np
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path('w134-hydro')
r=list(csv.DictReader(open(P/'country-seasonal-water.csv')))
ids=[f'P{i}' for i in range(143,148)]
summary=[]
for code in ids:
 q=[x for x in r if x['country_id']==code]
 g=np.array([float(x['generated_m3']) for x in q])
 for days in ['14d','91_25d']:
  d=np.array([float(x['gross_demand_'+days+'_m3']) for x in q])
  net=g-d
  # In indefinitely repeating seasons, if annual net >=0, max consecutive drawdown across wrap-around is ideal required buffer.
  dd=np.tile(net,2); ideal=max(0,max(-sum(dd[i:i+j]) for i in range(4) for j in range(1,5))) if net.sum()>=0 else None
  summary.append(dict(country_id=code,time_mapping=days,annual_domestic_generated_m3=g.sum(),annual_gross_demand_m3=d.sum(),annual_minimum_other_source_m3=max(0,d.sum()-g.sum()),seasonal_no_storage_minimum_other_source_sum_m3=np.maximum(0,d-g).sum(),max_season_no_storage_other_source_m3=np.maximum(0,d-g).max(),ideal_cyclic_storage_if_annual_sufficient_m3=ideal,actual_storage_capacity_m3=None))
with (P/'five-country-annual-bounds.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(summary[0])); w.writeheader();w.writerows(summary)
fig,ax=plt.subplots(2,1,figsize=(12,8),constrained_layout=True)
for a,code in zip(ax,['P145','P147']):
 q=[x for x in r if x['country_id']==code]; i=np.arange(4)
 for offset,key,label,color in [(-.3,'generated_m3','Domestic generation','#177e89'),(-.1,'gross_demand_14d_m3','14d demand (25% loss)','#ce8e36'),(.1,'gross_demand_91_25d_m3','91.25d demand (25% loss)','#a8554a'),(.3,'imports_gross_m3','Border inflow (NOT supply)','#718096')]:
  a.bar(i+offset,[float(x[key]) for x in q],.19,label=label,color=color)
 a.set_yscale('log'); a.set_xticks(i,['N spring','N summer','N autumn','N winter']);a.set_ylabel('m³/season (log scale)');a.grid(axis='y',alpha=.25);a.set_title(code+' | historical W109/L forcing rerouted on Hstrict')
ax[0].legend(ncols=2,loc='upper left')
fig.suptitle('WORLD134 — conditional seasonal water comparison; actual capacity unverified',fontsize=15)
fig.savefig(P/'LIVS-WORLD134-water.png',dpi=150)
