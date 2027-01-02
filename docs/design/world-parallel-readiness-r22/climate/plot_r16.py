import json
from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent;prev=P.parent.parent/'parallel-r15/climate'
fig,ax=plt.subplots(2,2,figsize=(11,8))
for name,ls in [('wave_B','-'),('wave_C','--')]:
 for c,marker,pp in [('R15Q','o',prev),('R16A','x',P),('R16P','+',P),('R16U','d',P),('R16G','s',P)]:
  r=[json.load(open(p)) for p in pp.glob(f'NUM-{name}-*-1250000-{c}-1-normal.json')];r=[q for q in r if q['completed']];r.sort(key=lambda x:x['cells'])
  if not r:continue
  for i,k in enumerate(['height_relative','pv_relative']):
   ax[0,i].loglog([q['cells'] for q in r],[q[k]*100 for q in r],marker=marker,ls=ls,label=f'{name[-1]} {c}')
for i,lab in enumerate(['Height %','PV %']):
 ax[0,i].axhline([2.5,5][i],ls=':',color='black',label='fixed magnitude gate');ax[0,i].set(xlabel='cells',ylabel=lab);ax[0,i].grid(True,which='both',alpha=.2);ax[0,i].legend(fontsize=7,ncol=2)
for name,ls in [('wave_B','-'),('wave_C','--')]:
 for c,marker in [('R16A','x'),('R16U','d'),('R16G','s')]:
  rr=[json.load(open(p)) for p in sorted(P.glob(f'TENDENCY-*-{c}.json'))]
  if not rr:continue
  for i,k in enumerate(['pressure_discrete_curl_relative_to_total','dh_relative']):
   v=[next(x[k] for x in r['checks'] if x['case']==name) for r in rr]
   ax[1,i].loglog([r['cells'] for r in rr],v,marker=marker,ls=ls,label=f'{name[-1]} {c}')
for i,y in enumerate(['Pressure curl / ref total tendency','Continuity tendency relative error']):
 ax[1,i].set(xlabel='cells',ylabel=y);ax[1,i].grid(True,which='both',alpha=.2);ax[1,i].legend(fontsize=8)
fig.suptitle('R16-A: compatible curl / pressure work (mean-state diagnostic only)');fig.tight_layout();fig.savefig(P/'review.png',dpi=150)
