import json,numpy as np
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent
A=json.loads((P/'AREA-RESULTS.json').read_text());N=json.loads((P/'NONLINEAR-RESULTS.json').read_text());n=N['runs'][:3];a=A['runs'][1::2]
fig,axs=plt.subplots(1,3,figsize=(12,4.2),layout='constrained')
x=[r['source_cells'] for r in a];f=axs[0]
f.loglog(x,[100*r['transport']['error'] for r in n],'o-',label='Nonlinear scalar');f.loglog(x,[100*r['balance']['relative_residual'] for r in n],'s-',label='Steady momentum residual');f.set(xlabel='Voronoi cells',ylabel='Relative error (%)',title='A. Independent sphere tests');f.legend();f.grid(True,which='both',alpha=.25)
f=axs[1];f.loglog(x,[r['column_rel_max'] for r in a],'o-',label='Source area');f.loglog(x,[r['row_abs_max'] for r in a],'s-',label='Target area');f.axhline(1e-9,color='tab:red',ls='--',label='Source gate');f.set(xlabel='Voronoi cells',ylabel='Area error',title='B. Unbalanced overlap');f.legend();f.grid(True,which='both',alpha=.25)
f=axs[2];f.loglog(x,[100*r['analytic_target_l2'] for r in a],'o-',color='tab:orange');f.set(xlabel='Voronoi cells',ylabel='Target shape L2 (%)',title='C. Piecewise constant field');f.grid(True,which='both',alpha=.25)
fig.suptitle('LIVS R03 | Limited numerical evidence — no global climate qualification',fontsize=11);fig.savefig(P/'r03-climate.png',dpi=120);plt.close(fig)
