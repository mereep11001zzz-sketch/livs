import json,glob
from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent;prev=P.parent.parent/'parallel-r14/climate'
fig,ax=plt.subplots(2,2,figsize=(11,8))
for name,ls in [('wave_B','-'),('wave_C','--')]:
 for c,marker,pp in [('R14V','o',prev),('R15Q','s',P),('R15C','^',P)]:
  r=[]
  for p in pp.glob(f'NUM-{name}-*-1250000-{c}-1-normal.json'):
   v=json.load(open(p));
   if v['completed']:r.append(v)
  if not r:continue
  r.sort(key=lambda x:x['cells'])
  for i,k in enumerate(['height_relative','pv_relative']):
   ax[0,i].loglog([q['cells'] for q in r],[q[k]*100 for q in r],marker=marker,ls=ls,label=f'{name[-1]} {c}')
for i,lab in enumerate(['Height %','PV %']):
 ax[0,i].axhline([2.5,5][i],ls=':',color='black',label='fixed magnitude gate');ax[0,i].set(xlabel='cells',ylabel=lab);ax[0,i].grid(True,which='both',alpha=.2);ax[0,i].legend(fontsize=7,ncol=2)
for name in ['VectorEdge','LocalCirculation','LocalCubic']:
 rows=[json.load(open(f)) for f in sorted(P.glob('OFFGRID-*.json'))]
 if not rows:continue
 ax[1,0].loglog([x['cells'] for x in rows],[next(i['max_scaled_condition'] for i in x['geometry'] if i['candidate']==name) for x in rows],marker='o',label=name)
 ax[1,1].loglog([x['cells'] for x in rows],[next(i['curl_absolute_scaled'] for i in x['checks'] if i['candidate']==name and i['field']=='nonpolynomial') for x in rows],marker='o',label=name)
for i,y in enumerate(['Scaled condition number','Held-out arc curl error x R']):
 ax[1,i].set(xlabel='cells',ylabel=y);ax[1,i].grid(True,which='both',alpha=.2);ax[1,i].legend(fontsize=8)
fig.suptitle('R15-A: mean-state diagnostics (not global qualification)');fig.tight_layout();fig.savefig(P/'review.png',dpi=150)
