import json
from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent;fig,ax=plt.subplots(2,2,figsize=(11,8))
for n,ls in [('wave_B','-'),('wave_C','--')]:
 for c,marker in [('R24H','s'),('R25T','o'),('R25C','^'),('R25P','D')]:
  rows=[json.load(open(p)) for p in P.glob(f'NUM-{n}-*-1250000-{c}-1-normal.json')];rows=[r for r in rows if r.get('completed')];rows.sort(key=lambda r:r['cells'])
  if not rows:continue
  ax[0,0].loglog([r['cells'] for r in rows],[r['pv_relative']*100 for r in rows],marker=marker,ls=ls,label=f'{n[-1]} {c}')
  ax[0,1].loglog([r['cells'] for r in rows],[r['velocity_relative']*100 for r in rows],marker=marker,ls=ls,label=f'{n[-1]} {c}')
for n,ls in [('wave_B','-'),('wave_C','--')]:
 for c,marker in [('R25T','o'),('R25C','^'),('R25P','D')]:
  rows=[json.load(open(p)) for p in P.glob(f'INDEPENDENT-MODES-*-{c}.json')];rows.sort(key=lambda r:r['cells'])
  if not rows:continue
  vals=[next(v['values'][c] for v in r['independent_rhs'] if v['case']==n) for r in rows]
  ax[1,0].loglog([r['cells'] for r in rows],[v['pv_tendency_error']*100 for v in vals],marker=marker,ls=ls,label=f'{n[-1]} {c}')
  ax[1,1].loglog([r['cells'] for r in rows],[v['actual_flux_error']*100 for v in vals],marker=marker,ls=ls,label=f'{n[-1]} {c}')
for a,lab in zip(ax.ravel(),['Evolved PV error %','Evolved velocity error %','Independent PV tendency relative %','Independent flux residual %']):
 a.set(xlabel='cells',ylabel=lab);a.grid(True,which='both',alpha=.2);a.legend(fontsize=7,ncol=2)
fig.suptitle('R25-A: local toroidal reconstruction vs rank-preserving pressure/mass replacement');fig.tight_layout();fig.savefig(P/'review.png',dpi=150)
