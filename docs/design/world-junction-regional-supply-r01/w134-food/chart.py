from pathlib import Path
import csv,numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
d=list(csv.DictReader((P/'country-scenario-summary.csv').open()))
sc=list(dict.fromkeys(x['scenario'] for x in d));cs=list(dict.fromkeys(x['country_id'] for x in d))
fig,axes=plt.subplots(1,2,figsize=(12,5.7),layout='constrained')
for ax,key,ttl in zip(axes,['food_unmet_equiv','life_net_water_unmet_m3'],['Unmet food · million meal-equivalents','Unmet life water · million m³']):
 a=np.array([[float(next(x for x in d if x['country_id']==c and x['scenario']==s)[key])/1e6 for s in sc] for c in cs])
 im=ax.imshow(a,cmap='YlOrRd',aspect='auto',vmin=0)
 ax.set_xticks(range(len(sc)),[s.split('_',1)[0] for s in sc]);ax.set_yticks(range(len(cs)),cs);ax.set_title(ttl)
 for i in range(len(cs)):
  for j in range(len(sc)):
   v=a[i,j];ax.text(j,i,f'{v:.2f}',ha='center',va='center',color='white' if v> .5*a.max() else 'black',fontsize=11)
 fig.colorbar(im,ax=ax,shrink=.8)
fig.suptitle('WORLD134 • 56-world-day conditional resource-balance stress test\nNo actual yield, infrastructure capacity, entitlement, or adoption established',fontsize=13)
fig.savefig(P/'WORLD134-food-water.png',dpi=160)
