import csv,numpy as np
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path('w136-hydro');r=list(csv.DictReader(open(P/'five-country-calibration.csv')))
ids=['P143','P144','P145','P146','P147'];ref=np.array([62,78,121,80,402]); names=['L_baseline','bucket_uncalibrated','P_only','ET_only','P_ET_bucket_joint']
colors=['#a45b4e','#ac9270','#6c9ba2','#9b83be','#356b86']
fig,axs=plt.subplots(2,1,figsize=(13,8),constrained_layout=True)
i=np.arange(5)
for a,k,title in [(axs[0],'land_P_mm','Precipitation (reference long-term national means: not calibration target)'),(axs[1],'generated_mm','Runoff potential (not water supply)')]:
 for j,name in enumerate(names):
  vals=[float(next(q[k] for q in r if q['country_id']==cid and q['scenario']==name)) for cid in ids]
  a.bar(i+(j-2)*.16,vals,.155,label=name,color=colors[j])
 if k=='land_P_mm':a.scatter(i,ref,marker='D',color='black',s=42,label='FAO 2008 Earth reference')
 a.set_yscale('log');a.set_xticks(i,ids);a.set_ylabel('mm/model-year (log scale)');a.grid(axis='y',alpha=.3);a.set_title(title)
axs[0].legend(loc='upper right',fontsize=8,ncol=3)
fig.suptitle('WORLD136: geographic conditional land-budget sensitivity — climate and supply unverified')
fig.savefig(P/'LIVS-WORLD136-water.png',dpi=155)
