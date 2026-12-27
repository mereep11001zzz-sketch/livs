import csv,numpy as np,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path('w137-hydro');r=list(csv.DictReader(open(P/'snow-drift-audit.csv')));x=np.load(P/'regional-snow-arrays.npz');q=np.where(x['indices']==47172)[0][0]
names=[v['scenario'] for v in r];labels=['W136 fixed 8y','Fixed actual melt 16y','Original T potential 16y','T + energy 14d 16y','T + energy 91.25d 16y'];colors=['#ae5f4f','#d29e58','#457b9d','#2a9d8f','#5674b0']
fig,axs=plt.subplots(2,1,figsize=(12,8),constrained_layout=True)
for k,(n,label,col) in enumerate(zip(names,labels,colors)):
 axs[0].bar(k,float(r[k]['original_failure_snow_drift_mm']),color=col)
 axs[1].bar(k,float(r[k]['max_total_drift_mm']),color=col)
for a,title in [(axs[0],'Original failure cell 47172: snow inventory annual change'),(axs[1],'Maximum annual combined snow / soil / groundwater inventory change')]:
 a.set_xticks(range(5),labels,rotation=8);a.set_ylabel('mm water equivalent / model year');a.set_title(title);a.grid(axis='y',alpha=.25)
fig.suptitle('WORLD137 — common historical temperature, conditional land water model')
fig.savefig(P/'LIVS-WORLD137-snow.png',dpi=155)
