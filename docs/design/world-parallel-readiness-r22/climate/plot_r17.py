import json
from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent;prev=P.parent.parent/'parallel-r16/climate'
fig,ax=plt.subplots(2,2,figsize=(11,8))
for name,ls in [('wave_B','-'),('wave_C','--')]:
 for c,marker,pp in [('R16G','o',prev),('R17D','s',P)]:
  r=[json.load(open(p)) for p in pp.glob(f'NUM-{name}-*-1250000-{c}-1-normal.json')];r=[q for q in r if q['completed']];r.sort(key=lambda x:x['cells'])
  if not r:continue
  ax[0,0].loglog([q['cells'] for q in r],[q['pv_relative']*100 for q in r],marker=marker,ls=ls,label=f'{name[-1]} {c}')
  costs=[json.load(open(pp/f"COST-{q['case']}-{q['level']}-{q['radius_m']}-{q['candidate']}-1-normal.json")) for q in r]
  ax[0,1].loglog([q['cells'] for q in r],[q['full_run_cpu_s'] for q in costs],marker=marker,ls=ls,label=f'{name[-1]} {c}')
for i,lab in enumerate(['PV relative %','Full CPU seconds']):
 ax[0,i].set(xlabel='cells',ylabel=lab);ax[0,i].grid(True,which='both',alpha=.2);ax[0,i].legend(fontsize=8)
rows=[json.load(open(p)) for p in sorted(P.glob('ORDER-[2345].json'))]
for name in ['R16MMD','MMD_SYM','COL_SYM','RCM','ND']:
 if not rows:continue
 ax[1,0].loglog([r['cells'] for r in rows],[next(q['lu_nnz'] for q in r['checks'] if q['ordering']==name) for r in rows],marker='o',label=name)
 cost=[json.load(open(P/f"ORDER-COST-{r['level']}.json")) for r in rows]
 ax[1,1].loglog([r['cells'] for r in rows],[next(q['solve64_cpu_s'] for q in c if q['ordering']==name) for c in cost],marker='o',label=name)
for i,y in enumerate(['LU nonzeros','64 solves CPU seconds']):
 ax[1,i].set(xlabel='cells',ylabel=y);ax[1,i].grid(True,which='both',alpha=.2);ax[1,i].legend(fontsize=8)
fig.suptitle('R17-A: same compatible complex, measured sparse projection cost');fig.tight_layout();fig.savefig(P/'review.png',dpi=150)
