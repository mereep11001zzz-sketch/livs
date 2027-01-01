import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
P=Path(__file__).parent;fig,ax=plt.subplots(1,2,figsize=(10,4.5));cs=[162,642,2562]
for c in ['R12','R12Q']:
 r=[json.load(open(P/f'NUM-wave_B-{l}-1250000-{c}-1-normal.json')) for l in [2,3,4]];ax[0].loglog(cs,[100*x['height_relative'] for x in r],'-o',label=c);ax[1].loglog(cs,[100*x['pv_relative'] for x in r],'-o',label=c)
 if (P/'NUM-wave_B-5-1250000-R12-1-normal.json').exists() and c=='R12':
  x=json.load(open(P/'NUM-wave_B-5-1250000-R12-1-normal.json'));ax[0].plot([cs[-1],10242],[100*r[-1]['height_relative'],100*x['height_relative']],'-o');ax[1].plot([cs[-1],10242],[100*r[-1]['pv_relative'],100*x['pv_relative']],'-o')
ax[0].axhline(2.5,ls='--',c='r');ax[1].axhline(5,ls='--',c='r');ax[0].set_ylabel('Height relative L2 (%)');ax[1].set_ylabel('PV relative L2 (%)')
for a in ax:a.set_xlabel('Cells');a.grid();a.legend();a.set_xticks(cs+[10242],['162','642','2,562','10,242'])
fig.tight_layout();fig.savefig(P/'pressure-convergence.png',dpi=140)
