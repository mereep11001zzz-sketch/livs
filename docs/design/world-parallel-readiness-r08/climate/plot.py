import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent
b=[next(r for r in json.load(open(P/f'NUM-{lev}-1250000.json')) if r['candidate']=='baseline_adj_f05' and r['case']=='moving') for lev in (3,4)]
a=[next(r for r in json.load(open(P/f'MOMENT-{lev}-1250000.json')) if r['case']=='moving') for lev in (2,3,4)]
fig,ax=plt.subplots(figsize=(8,5));
for r,label in [(b,'R07 local adjoint'),(a,'R08 geometry moment corrected')]:ax.loglog([x['cells'] for x in r],[100*x['height_relative'] for x in r],'-o',label=label)
ax.axhline(2.5,c='r',ls='--',label='Frozen 2.5% height gate');ax.set_xlabel('Cell count');ax.set_ylabel('Moving height relative L2 (%)');ax.set_xticks([162,642,2562],['162','642','2,562']);ax.legend();ax.grid();fig.tight_layout();fig.savefig(P/'convergence.png',dpi=130)
