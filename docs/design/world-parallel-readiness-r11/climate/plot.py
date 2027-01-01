import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
P=Path(__file__).parent;fig,axs=plt.subplots(1,2,figsize=(10,4.6));cs=[162,642,2562]
for k in ['R09','R11']:
 r=[json.load(open(P/f'NUM-wave_B-{l}-1250000-{k}-1-normal.json')) for l in (2,3,4)]
 for est,ls in [('legacy','-'),('gauss','--'),('least_squares',':')]:axs[0].loglog(cs,[100*x['pv_estimators'][est] for x in r],ls+'o',label=f'{k} / {est}')
 axs[1].loglog(cs,[100*x['height_relative'] for x in r],'-o',label=k)
axs[0].set_title('Wave B: evaluator vs dynamics');axs[1].set_title('Wave B: height');axs[0].set_ylabel('PV relative L2 (%)');axs[1].set_ylabel('Height relative L2 (%)');axs[1].axhline(2.5,ls='--',c='r',label='Frozen height gate')
for a in axs:a.set_xticks(cs,['162','642','2,562']);a.set_xlabel('Cells');a.grid();a.legend(fontsize=7)
fig.tight_layout();fig.savefig(P/'pv-separation.png',dpi=140)
