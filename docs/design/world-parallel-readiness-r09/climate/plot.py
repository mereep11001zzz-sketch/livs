import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
P=Path(__file__).parent
fig,ax=plt.subplots(1,2,figsize=(10,4),sharey=True)
for a,name in zip(ax,['zonal_wave','heldout_wave']):
 for cand,lab in [('R07','R07'),('R08','R08 cap 300'),('R09-geometry1200','R09 cap 1200')]:
  q=[]
  for lev in (2,3,4):
   pref='REFINED' if cand.startswith('R09') else 'NUM';r=next(r for r in json.load(open(P/f'{pref}-{name}-{lev}-1250000.json')) if r['candidate']==cand and r['nmult']==1 and r['control'] is None);q.append(r)
  a.loglog([r['cells'] for r in q],[100*r['height_relative'] for r in q],'-o',label=lab)
 a.axhline(2.5,color='r',ls='--',label='Frozen height threshold');a.set_title(name);a.set_xlabel('Cells');a.set_xticks([162,642,2562],['162','642','2,562']);a.grid();a.legend(fontsize=8)
ax[0].set_ylabel('Height relative L2 (%)');fig.tight_layout();fig.savefig(P/'nonlinear-convergence.png',dpi=140)
