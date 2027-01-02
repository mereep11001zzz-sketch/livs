import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
P=Path(__file__).parent;fig,axs=plt.subplots(2,2,figsize=(10,7),sharex=True)
for row,name in zip(axs,['wave_B','wave_C']):
 for c in ['R14D','R14V','R14F']:
  lev=[2,3,4]
  if name=='wave_B' and c=='R14V' and (P/f'NUM-{name}-5-1250000-{c}-1-normal.json').exists():lev+=[5]
  vals=[json.load(open(P/f'NUM-{name}-{l}-1250000-{c}-1-normal.json')) for l in lev];cs=[r['cells'] for r in vals]
  row[0].loglog(cs,[100*r['height_relative'] for r in vals],'-o',label=c)
  row[1].loglog(cs,[100*r['pv_relative'] for r in vals],'-o',label=c+' actual')
  if c=='R14D':row[1].loglog(cs,[100*r['pv_estimators']['vector'] for r in vals],'--o',label='R14D vector evaluator only')
 row[0].axhline(2.5,ls=':',c='r');row[1].axhline(5,ls=':',c='r');row[0].set_ylabel(name+' height L2 (%)');row[1].set_ylabel(name+' PV L2 (%)')
 for a in row:a.grid();a.legend(fontsize=7);a.set_xticks([162,642,2562,10242],['162','642','2,562','10,242'])
for a in axs[-1]:a.set_xlabel('Cells')
fig.tight_layout();fig.savefig(P/'pv-vector-convergence.png',dpi=140)
