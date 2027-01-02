import json
from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent;fig,ax=plt.subplots(2,2,figsize=(11,8))
for name,ls in [('wave_B','-'),('wave_C','--')]:
 for c,marker in [('R19H','o'),('R19A','x'),('R19B','s'),('R19Q','^')]:
  r=[json.load(open(p)) for p in P.glob(f'NUM-{name}-*-1250000-{c}-1-normal.json')];r=[q for q in r if q['completed']];r.sort(key=lambda x:x['cells'])
  if not r:continue
  for i,k in enumerate(['height_relative','pv_relative']):
   ax[0,i].loglog([q['cells'] for q in r],[q[k]*100 for q in r],marker=marker,ls=ls,label=f'{name[-1]} {c}')
  costs=[json.load(open(P/f"COST-{q['case']}-{q['level']}-{q['radius_m']}-{q['candidate']}-1-normal.json")) for q in r]
  ax[1,0].loglog([q['cells'] for q in r],[q['full_run_cpu_s'] for q in costs],marker=marker,ls=ls,label=f'{name[-1]} {c}')
 for target,marker in [('moment_corrected','o'),('product_corrected','s'),('quadrature_corrected','^')]:
  rr=[json.load(open(p)) for p in sorted(P.glob('QUADRATURE-REFERENCE-*.json'))]
  if rr:ax[1,1].loglog([r['cells'] for r in rr],[100*next(x['divergence_relative'] for x in r['checks'] if x['case']==name and x['target']==target) for r in rr],marker=marker,ls=ls,label=f'{name[-1]} {target}')
for a,lab in zip(ax.ravel(),['Height relative %','PV relative %','Full CPU seconds','Independent flux divergence error %']):
 a.set(xlabel='cells',ylabel=lab);a.grid(True,which='both',alpha=.2);a.legend(fontsize=7,ncol=2)
fig.suptitle('R19-A: mean PV flux, actual dynamics and reduced solve');fig.tight_layout();fig.savefig(P/'review.png',dpi=150)
