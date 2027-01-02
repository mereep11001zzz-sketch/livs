import json
from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent;fig,ax=plt.subplots(2,2,figsize=(11,8))
for name,ls in [('wave_B','-'),('wave_C','--')]:
 for c,marker in [('R19Q','o'),('R20Q','s'),('R20B','x'),('R20M','d'),('R20T','^')]:
  r=[json.load(open(p)) for p in P.glob(f'NUM-{name}-*-1250000-{c}-1-normal.json')];r=[q for q in r if q['completed']];r.sort(key=lambda x:x['cells'])
  if not r:continue
  ax[0,0].loglog([q['cells'] for q in r],[q['pv_relative']*100 for q in r],marker=marker,ls=ls,label=f'{name[-1]} {c}')
  ax[0,1].loglog([q['cells'] for q in r],[q['height_relative']*100 for q in r],marker=marker,ls=ls,label=f'{name[-1]} {c}')
for model,mark,pre in [('QuadraturePV','o','ESTIMATOR-'),('CubicQuadrature','s','ESTIMATOR-'),('ProjectedToroidal','^','TOROIDAL-ESTIMATOR-')]:
 rr=[json.load(open(p)) for p in sorted(P.glob(pre+'[2345].json'))]
 for name,ls in [('wave_B','-'),('wave_C','--')]:
  if rr:ax[1,0].loglog([r['cells'] for r in rr],[100*next(x['compatible_curl_relative'] for x in r['checks'] if x['case']==name and x['model']==model) for r in rr],marker=mark,ls=ls,label=f'{name[-1]} {model}')
rr=[json.load(open(p)) for p in sorted(P.glob('PRESSURE-CACHE-COST-*.json'))]
for k in ['cold','warm','tampered']:
 if rr:ax[1,1].loglog([162,642,2562][:len(rr)],[r[k]['cpu_s'] for r in rr],marker='o',label=k)
for a,lab in zip(ax.ravel(),['PV relative %','Height relative %','Independent compatible curl error %','Pressure geometry CPU seconds']):
 a.set(xlabel='cells',ylabel=lab);a.grid(True,which='both',alpha=.2);a.legend(fontsize=7,ncol=2)
fig.suptitle('R20-A: projected mean circulation and exact cache');fig.tight_layout();fig.savefig(P/'review.png',dpi=150)
