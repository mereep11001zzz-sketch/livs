from pathlib import Path
import json,csv,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path('w141-hydro');r=list(csv.DictReader(open(P/'coupled-seasonal.csv')));q=json.load(open(P/'coupled-results.json'))
fig,axs=plt.subplots(2,1,figsize=(12,8),constrained_layout=True)
for name,c in q['cases'].items():
 s=[x for x in r if x['name']==name]
 if not s:continue
 t=[float(x['calendar_day']) for x in s];sst=[float(x['SST_C_mean']) for x in s];pr=np.cumsum([float(x['P_mm_mean']) for x in s])
 label=name+(' (partial)' if not c['complete'] else '')
 axs[0].plot(t,sst,'o-',label=label);axs[1].plot(t,pr,'o-',label=label)
axs[0].set_ylabel('Mean finite SST °C');axs[1].set_ylabel('Cumulative local P mm')
for a in axs:a.set_xlabel('Displayed calendar days (56/year)');a.grid(alpha=.3)
axs[0].legend(ncol=2,fontsize=8);fig.suptitle('WORLD141 — independent physical clocks / synthetic coastal ring, not adopted climate')
fig.savefig(P/'LIVS-WORLD141-clock-coast.png',dpi=150)
