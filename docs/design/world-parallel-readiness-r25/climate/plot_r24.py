import json
from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent;fig,ax=plt.subplots(2,2,figsize=(11,8))
for n,ls in [('wave_B','-'),('wave_C','--')]:
 for c,marker in [('R22T','s'),('R24G','o'),('R24H','^')]:
  rows=[json.load(open(p)) for p in P.glob(f'NUM-{n}-*-1250000-{c}-1-normal.json')];rows.sort(key=lambda r:r['cells'])
  if not rows:continue
  ax[0,0].loglog([r['cells'] for r in rows],[r['pv_relative']*100 for r in rows],marker=marker,ls=ls,label=f'{n[-1]} {c}')
  ax[0,1].loglog([r['cells'] for r in rows],[r['velocity_relative']*100 for r in rows],marker=marker,ls=ls,label=f'{n[-1]} {c}')
for p in sorted(P.glob('INDEPENDENT-MODES-*.json')):
 r=json.load(open(p));l=r['level']
 for j,mode in [(0,'toroidal'),(1,'poloidal')]:
  rows=[x for x in r['rows'][:10] if x['mode']==mode]
  a=ax[1,j]
  a.loglog([x['degree'] for x in rows],[x['old_error'] for x in rows],marker='x',ls='--',label=f'L{l} old')
  a.loglog([x['degree'] for x in rows],[x['new_error'] for x in rows],marker='o',label=f'L{l} augmented')
for a,lab,x in zip(ax.ravel(),['Evolved PV error %','Evolved velocity error %','Independent toroidal curl error','Independent poloidal curl leak/(u/R)'],['cells','cells','analytic degree','analytic degree']):
 a.set(xlabel=x,ylabel=lab);a.grid(True,which='both',alpha=.2);a.legend(fontsize=7,ncol=2)
fig.suptitle('R24-A: geometric poloidal null augmentation, independently integrated modal response');fig.tight_layout();fig.savefig(P/'review.png',dpi=150)
