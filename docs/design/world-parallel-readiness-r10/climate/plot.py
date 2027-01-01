import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
P=Path(__file__).parent;fig,ax=plt.subplots(1,2,figsize=(10,4),sharey=True)
for a,name in zip(ax,['wave_A','wave_B']):
 for cand in ['R07','R09']:
  r=[json.load(open(P/f'NUM-{name}-{l}-1250000-{cand}-1-normal.json')) for l in (2,3,4)];a.loglog([x['cells'] for x in r],[100*x['height_relative'] for x in r],'-o',label=cand)
 q=json.load(open(P/f'NUM-{name}-4-1250000-R08-1-normal.json'));a.scatter([q['cells']],[100*q['height_relative']],label='R08',marker='s');a.axhline(2.5,color='r',ls='--',label='Frozen height gate');a.set_title(name);a.set_xlabel('Cells');a.set_xticks([162,642,2562],['162','642','2,562']);a.grid();a.legend(fontsize=8)
ax[0].set_ylabel('Height relative L2 (%)');fig.tight_layout();fig.savefig(P/'nonaxisymmetric-convergence.png',dpi=140)
