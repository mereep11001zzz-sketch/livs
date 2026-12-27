import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,csv
from pathlib import Path
P=Path(__file__).resolve().parent
rs=list(csv.DictReader((P/'annual.csv').open()));part=list(csv.DictReader((P/'field-partition-seasonal.csv').open()))
ss=['BASELINE_PARTITION','LEGACY_MOIST','SATURATION_MOIST','BASELINE_RAIN','LEGACY_RAIN','SAT_RAIN','PHYSICAL365_RAIN']
fig,ax=plt.subplots(2,1,figsize=(13,8),layout='constrained')
for s in ss:
 a=[r for r in rs if r['scenario']==s];x=range(1,7);y=[sum(float(r['cereal_harvest_t']) for r in a if int(r['world_year'])==i) for i in x]
 ax[0].plot(x,y,'o-',label=s)
ax[0].set(xlabel='World year (56 days)',ylabel='Harvest cereal · tonnes',title='Crop phenology and same-cell water partition');ax[0].legend(ncol=3,fontsize=8);ax[0].grid(alpha=.2)
cs=['P143','P144','P145','P146','P147'];cl=list(dict.fromkeys(r['climate'] for r in part));w=.8/len(cl)
for j,k in enumerate(cl):
 a=[sum(float(r['crop_baseline_land_P_m3']) for r in part if r['climate']==k and r['country_id']==c)/1e6 for c in cs]
 ax[1].bar(np.arange(5)+w*(j-(len(cl)-1)/2),a,w,label=k)
ax[1].set_xticks(range(5),cs);ax[1].set_ylabel('Plot precipitation · million m³ / model year');ax[1].set_title('Exclusive crop-area fraction, not national rainfall transferred');ax[1].legend(ncol=3,fontsize=8)
status='new moisture arrays included' if any(r['climate'].startswith('saturation_transport') for r in part) else 'W137 fallback only; new transport not yet available'
fig.suptitle('WORLD138 • '+status+'\nCandidate boundaries, no actual yields, water rights or nutrition claim',fontsize=14)
fig.savefig(P/'WORLD138-crop-water.png',dpi=140)
