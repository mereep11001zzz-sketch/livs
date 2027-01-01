import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
P=Path(__file__).parent
d=json.loads((P/'TRACK-SUMMARY.json').read_text())
rows=[r for r in d['finest_long'] if r['completed'] and r['case']=='moving']
names=[r['method'].replace('LOCAL-ADJOINT-RESULTS','Local adjoint').replace('LOCAL-SPLIT-RESULTS','Local split').replace('  ',' ').strip(' /') for r in rows]
fig,axs=plt.subplots(1,2,figsize=(13,6),sharey=True,layout='constrained')
for ax,metric,threshold,title in zip(axs,['height_relative','pv_relative'],[.025,.05],['Moving equilibrium: height error','Moving equilibrium: PV error']):
 vals=[r[metric]*100 for r in rows]
 ax.barh(names,vals,color=['#2d8ca0' if v<100*threshold else '#c55239' for v in vals]);ax.axvline(100*threshold,ls='--',color='k',label='Frozen benchmark limit');ax.set_xlabel('Relative error (%)');ax.set_title(title);ax.legend();ax.grid(axis='x',alpha=.2)
axs[0].invert_yaxis()
fig.suptitle('R06 | 2562 cells, tΩ=2, analytic test — no global climate qualification')
fig.savefig(P/'moving-comparison.png',dpi=140)
