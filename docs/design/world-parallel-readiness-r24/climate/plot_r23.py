import json
from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent;fig,ax=plt.subplots(2,2,figsize=(11,8))
for n,ls in [('wave_B','-'),('wave_C','--')]:
 for c,marker in [('R22T','s'),('R23E','o'),('R23K','^')]:
  rows=[json.load(open(p)) for p in P.glob(f'NUM-{n}-*-1250000-{c}-1-normal.json')];rows.sort(key=lambda r:r['cells'])
  if not rows:continue
  ax[0,0].loglog([r['cells'] for r in rows],[r['pv_relative']*100 for r in rows],marker=marker,ls=ls,label=f'{n[-1]} {c}')
  ax[0,1].loglog([r['cells'] for r in rows],[r['graph_roughness_diagnostic']['total_pv_error']['mesh_scaled_dirichlet'] for r in rows],marker=marker,ls=ls,label=f'{n[-1]} {c}')
for p in sorted(P.glob('PROJECTION-SPECTRUM-*.json')):
 r=json.load(open(p));l=r['level']
 for j,mode in [(0,'toroidal'),(1,'poloidal')]:
  rows=[x for x in r['rows'][:10] if x['mode']==mode]
  a=ax[1,j]
  a.loglog([x['degree'] for x in rows],[x['raw_error'] for x in rows],marker='x',ls='--',label=f'L{l} raw')
  a.loglog([x['degree'] for x in rows],[x['compatible_error'] for x in rows],marker='o',label=f'L{l} compatible')
for a,lab,x in zip(ax.ravel(),['Evolved PV error %','PV error mesh-scaled graph Dirichlet','Toroidal curl relative error','Poloidal curl leak / (u/R)'],['cells','cells','analytic degree','analytic degree']):
 a.set(xlabel=x,ylabel=lab);a.grid(True,which='both',alpha=.2);a.legend(fontsize=7,ncol=2)
fig.suptitle('R23-A: true adjoint, evolved roughness and independent projection modes (axis 1)');fig.tight_layout();fig.savefig(P/'review.png',dpi=150)
