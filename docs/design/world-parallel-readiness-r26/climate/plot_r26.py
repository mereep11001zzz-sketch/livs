import json
from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent;fig,ax=plt.subplots(2,2,figsize=(11,8))
matched=json.load(open(P/'MATCHED-R25.json'))['rows'];old_high=json.load(open(P/'FROZEN-HIGH-B.json'))
for n,ls in [('wave_B','-'),('wave_C','--')]:
 current=[json.load(open(p)) for p in P.glob(f'NUM-{n}-*-1250000-R26P-1-normal.json')];current=[r for r in current if r.get('completed')];current.sort(key=lambda r:r['cells'])
 old=[r for r in matched if r['case']==n]
 for a,k in zip(ax.ravel()[:3],['height_relative','velocity_relative','pv_relative']):
  xx=[10*4**r['level']+2 for r in old];yy=[r[k]['old']*100 for r in old]
  if n=='wave_B':xx.append(old_high['cells']);yy.append(old_high[k]*100)
  a.loglog(xx,yy,marker='x',ls=ls,label=n[-1]+' frozen R25P')
  a.loglog([r['cells'] for r in current],[r[k]*100 for r in current],marker='o',ls=ls,label=n[-1]+' R26P')
d=json.load(open(P/'HIGH-PRESSURE-DIAG.json'))['diag'];a=ax[1,1]
a.bar(['Initial 2400','Refined 3096'],[d['initial_dual_residual'],d['dual_relative_residual']],color=['tab:red','tab:blue']);a.axhline(1e-8,color='black',ls='--',label='unchanged gate');a.set_yscale('log');a.set(ylabel='Full dual relative residual');a.legend()
for a,lab in zip(ax.ravel()[:3],['Height error %','Velocity error %','PV error %']):a.set(xlabel='cells',ylabel=lab);a.grid(True,which='both',alpha=.2);a.legend(fontsize=7)
fig.suptitle('R26-A: same geometry equations, full residual restart; C high evolution when complete');fig.tight_layout();fig.savefig(P/'review.png',dpi=150)
