import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
P=Path(__file__).parent;fig,ax=plt.subplots(2,2,figsize=(10,7),sharex=True)
for row,name in zip(ax,['wave_B','wave_C']):
 for c in ['R13P','R13A','R13L']:
  lev=([3,4] if c=='R13L' else [2,3,4]);
  if name=='wave_B' and c=='R13A' and (P/f'NUM-{name}-5-1250000-{c}-1-normal.json').exists():lev+=[5]
  vals=[json.load(open(P/f'NUM-{name}-{l}-1250000-{c}-1-normal.json')) for l in lev];cs=[x['cells'] for x in vals]
  for a,k in zip(row,['height_relative','pv_relative']):a.loglog(cs,[100*x[k] for x in vals],'-o',label=c)
  if c!='R13P':row[0].loglog(cs,[100*x['raw_mean_vs_point_height_relative'] for x in vals],'--',label=c+' raw vs point')
 row[0].axhline(2.5,ls=':',c='r');row[1].axhline(5,ls=':',c='r');row[0].set_ylabel(name+' height L2 (%)');row[1].set_ylabel(name+' PV L2 (%)')
 for a in row:a.grid();a.legend(fontsize=7);a.set_xticks([162,642,2562,10242],['162','642','2,562','10,242'])
for a in ax[-1]:a.set_xlabel('Cells')
fig.tight_layout();fig.savefig(P/'representation-convergence.png',dpi=140)
