import csv,json,numpy as np
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path('w138-hydro');r=list(csv.DictReader(open(P/'five-country-moisture.csv')));names=[k['scenario'] for k in r if k['country_id']=='P143'];ids=[f'P{k}' for k in range(143,148)];colors=['#2a9d8f','#aaa','#ba823b','#5075b5','#704d91']
fig,axs=plt.subplots(2,1,figsize=(12,8),constrained_layout=True);i=np.arange(5);width=.8/len(names)
for a,key,title in [(axs[0],'land_P_mm','Generated or prior land precipitation'),(axs[1],'generated_mm','Routed runoff generation (not potable supply)')]:
 for j,n in enumerate(names):
  v=[max(1e-7,float(next(z[key] for z in r if z['country_id']==cid and z['scenario']==n))) for cid in ids]
  a.bar(i+(j-(len(names)-1)/2)*width,v,width*.9,label=n,color=colors[j%len(colors)])
 a.set_xticks(i,ids);a.set_yscale('log');a.set_ylabel('mm/model-year');a.set_title(title);a.grid(axis='y',alpha=.25)
axs[0].legend(ncol=2,fontsize=8);fig.suptitle('WORLD138 — conservative water transport does not prove calibrated weather')
fig.savefig(P/'LIVS-WORLD138-moisture.png',dpi=150)
