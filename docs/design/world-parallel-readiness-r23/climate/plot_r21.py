import json
from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent;fig,ax=plt.subplots(2,2,figsize=(11,8))
for name,ls in [('wave_B','-'),('wave_C','--')]:
 for c,marker in [('R20Q','o'),('R20T','x'),('R21K','s'),('R21T','^')]:
  r=[json.load(open(p)) for p in P.glob(f'NUM-{name}-*-1250000-{c}-1-normal.json')];r=[q for q in r if q['completed']];r.sort(key=lambda x:x['cells'])
  if not r:continue
  ax[0,0].loglog([q['cells'] for q in r],[q['pv_relative']*100 for q in r],marker=marker,ls=ls,label=f'{name[-1]} {c}')
  ax[0,1].loglog([q['cells'] for q in r],[q['pv_transport']['pv_flux_tendency_error_max'] for q in r],marker=marker,ls=ls,label=f'{name[-1]} {c}')
  costs=[json.load(open(P/f"COST-{q['case']}-{q['level']}-{q['radius_m']}-{q['candidate']}-1-normal.json")) for q in r]
  ax[1,0].loglog([q['cells'] for q in r],[q['full_run_cpu_s'] for q in costs],marker=marker,ls=ls,label=f'{name[-1]} {c}')
rr=[json.load(open(p)) for p in sorted(P.glob('LOCAL-CACHE-COST-*.json'))]
for k in ['cold_face','warm_face','tampered_face']:
 if rr:ax[1,1].loglog([162,642,2562][:len(rr)],[r[k]['cpu_s'] for r in rr],marker='o',label=k)
for a,lab in zip(ax.ravel(),['PV relative %','Max internal PV flux tendency relative error','Full CPU seconds','Local geometry CPU seconds']):
 a.set(xlabel='cells',ylabel=lab);a.grid(True,which='both',alpha=.2);a.legend(fontsize=7,ncol=2)
fig.suptitle('R21-A: two constrained residual directions and local geometry cache');fig.tight_layout();fig.savefig(P/'review.png',dpi=150)
