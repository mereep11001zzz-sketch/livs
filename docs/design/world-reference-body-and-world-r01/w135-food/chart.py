import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,csv
from pathlib import Path
P=Path(__file__).resolve().parent
d=list(csv.DictReader((P/'summary.csv').open()))
sc=list(dict.fromkeys(x['scenario'] for x in d));cs=list(dict.fromkeys(x['country_id'] for x in d))
fig,axes=plt.subplots(2,1,figsize=(13,7),layout='constrained')
for ax,key,ttl,den in zip(axes,['cereal_unmet_t','net_water_unmet_m3'],['Unmet cereal · tonnes (not complete food)','Unmet household water · thousand m³'],[1,1000]):
 a=np.array([[float(next(x for x in d if x['country_id']==c and x['scenario']==s)[key])/den for s in sc] for c in cs])
 im=ax.imshow(a,cmap='YlOrRd',aspect='auto',vmin=0);ax.set_title(ttl);ax.set_xticks(range(len(sc)),[s.replace('_','\n',1) for s in sc],fontsize=8);ax.set_yticks(range(len(cs)),cs)
 for i in range(len(cs)):
  for j in range(len(sc)):
   v=a[i,j];ax.text(j,i,f'{v:,.0f}',ha='center',va='center',color='white' if v>.53*a.max() else 'black',fontsize=9)
 fig.colorbar(im,ax=ax,shrink=.84)
fig.suptitle('WORLD135 • calibrated unit sensitivity / 56 world days\nCrop output, source rights and logistics remain hypothetical',fontsize=14)
fig.savefig(P/'WORLD135-cereal-water.png',dpi=165)
