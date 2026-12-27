from pathlib import Path
import csv,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
d=list(csv.DictReader((P/'summary.csv').open()))
sc=list(dict.fromkeys(x['scenario'] for x in d));cs=list(dict.fromkeys(x['country_id'] for x in d))
fig,axes=plt.subplots(2,1,figsize=(13,7),layout='constrained')
for ax,key,ttl,scale in zip(axes,['cereal_unmet_t','net_water_unmet_m3'],['Unmet cereal · tonnes (not full food)','Unmet household water · thousand m³'],[1,1000]):
 a=np.array([[float(next(x for x in d if x['country_id']==c and x['scenario']==s)[key])/scale for s in sc] for c in cs])
 im=ax.imshow(a,cmap='YlOrRd',aspect='auto',vmin=0);ax.set_title(ttl);ax.set_xticks(range(len(sc)),[s.replace('_','\n',1) for s in sc],fontsize=7);ax.set_yticks(range(len(cs)),cs)
 for i in range(len(cs)):
  for j in range(len(sc)):
   v=a[i,j];ax.text(j,i,f'{v:,.0f}',ha='center',va='center',color='white' if v>.53*a.max() else 'black',fontsize=8)
 fig.colorbar(im,ax=ax,shrink=.84)
fig.suptitle('WORLD136 • discrete logistics and shared-source capacity sensitivity\nHypothetical rights, cereal cycle and supply; not operational certification',fontsize=14)
fig.savefig(P/'WORLD136-discrete-logistics.png',dpi=165)
