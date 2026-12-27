import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import csv,numpy as np
from pathlib import Path
P=Path(__file__).resolve().parent
a=list(csv.DictReader((P/'annual.csv').open()));ev=list(csv.DictReader((P/'harvest-events.csv').open()))
sel=['LEGACY_COMPRESS','LITERAL_135','COLD','HEAT_DRY','RAIN_ONLY','PHYSICAL365','PHYSICAL365_RAIN','LIMITED_DONOR']
fig,ax=plt.subplots(2,1,figsize=(13,8),layout='constrained')
for s in sel:
 d=[x for x in a if x['scenario']==s];x=np.arange(1,7)
 y=[sum(float(z['cereal_harvest_t']) for z in d if int(z['world_year'])==i) for i in x]
 ax[0].plot(x,y,'o-',label=s,linewidth=1.5)
ax[0].set(xticks=x,xlabel='World year (56 days)',ylabel='Harvest · cereal tonnes',title='Five-country harvest across crop carry-over');ax[0].grid(alpha=.2);ax[0].legend(ncol=4,fontsize=8)
f=['LEGACY_COMPRESS','LITERAL_135','PHYSICAL365','PHYSICAL365_RAIN','LIMITED_DONOR','ROAD_ONLY','RESERVE_OUTAGE']
x=np.arange(len(f));u=[sum(float(z['cereal_unmet_t']) for z in a if z['scenario']==s) for s in f];w=[sum(float(z['life_net_water_unmet_m3']) for z in a if z['scenario']==s)/1000 for s in f]
ax[1].bar(x-.18,u,.36,color='#b66d3e',label='Cereal tonnes');t=ax[1].twinx();t.bar(x+.18,w,.36,color='#39849a',label='Water thousand m³');ax[1].set_xticks(x,[s.replace('_','\n',1) for s in f],fontsize=8);ax[1].set_ylabel('Unmet cereal tonnes');t.set_ylabel('Unmet net household water thousand m³');ax[1].legend(loc='upper left');t.legend(loc='upper right');ax[1].set_title('Finite shared donor and route stress, six years')
fig.suptitle('WORLD137 • daily crop development / conditional resource policy\nOld frozen thermal proxy, not calibrated cultivar or actual infrastructure',fontsize=14)
fig.savefig(P/'WORLD137-crop-carryover.png',dpi=155)
