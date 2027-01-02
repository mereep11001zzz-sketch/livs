import json
from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent;fig,ax=plt.subplots(2,2,figsize=(11,8))
for name,ls in [('wave_B','-'),('wave_C','--')]:
 for c,marker in [('R18U','o'),('R18E','x'),('R18L','s'),('R18H','^')]:
  r=[json.load(open(p)) for p in P.glob(f'NUM-{name}-*-1250000-{c}-1-normal.json')];r=[q for q in r if q['completed']];r.sort(key=lambda x:x['cells'])
  if not r:continue
  for i,k in enumerate(['height_relative','pv_relative']):
   ax[0,i].loglog([q['cells'] for q in r],[q[k]*100 for q in r],marker=marker,ls=ls,label=f'{name[-1]} {c}')
  ax[1,0].loglog([q['cells'] for q in r],[q['potential_enstrophy_relative'] for q in r],marker=marker,ls=ls,label=f'{name[-1]} {c}')
  rr=[json.load(open(p)) for p in sorted(P.glob(f'TENDENCY-*-{c}.json'))]
  if rr:
   ax[1,1].loglog([r['cells'] for r in rr],[next(x['pv_tendency_relative'] for x in r['checks'] if x['case']==name) for r in rr],marker=marker,ls=ls,label=f'{name[-1]} {c}')
for a,lab in zip(ax.ravel(),['Height relative %','PV relative %','Time integrated potential enstrophy drift','Independent exact-state PV tendency error']):
 a.set(xlabel='cells',ylabel=lab);a.grid(True,which='both',alpha=.2);a.legend(fontsize=7,ncol=2)
fig.suptitle('R18-A: constrained PV transport, mean-state diagnostics');fig.tight_layout();fig.savefig(P/'review.png',dpi=150)
