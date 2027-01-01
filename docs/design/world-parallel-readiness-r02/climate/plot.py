from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from run import geometry
P=Path(__file__).resolve().parent
x=json.loads((P/'RESULTS.json').read_text()); y=json.loads((P/'REFINED-RESULTS.json').read_text())
a=x['runs'][:3];b=y['runs'][:3];n=[r['cells'] for r in a]
plt.rcParams.update({'font.size':10,'figure.facecolor':'#f5f8fb'})
fig,axs=plt.subplots(1,3,figsize=(12,3.9),layout='constrained')
ax=axs[0]
mesh=geometry(2,1250000);p=mesh['p']
ax.scatter(p[:,0],p[:,2],c=p[:,1],s=15,cmap='coolwarm',edgecolors='#273449',linewidths=.2)
ax.set_aspect('equal');ax.set_title('A  Spherical mesh (162 cells)');ax.set_axis_off()
ax=axs[1]
ax.loglog(n,[r['waves'][0]['error'] for r in a], 'o-',label='Mode l=1')
ax.loglog(n,[r['waves'][1]['error'] for r in a], 's-',label='Mode l=2')
ax.loglog(n,[r['direct_layers']['relative_l2'] for r in b],'^-',label='Direct 2-layer')
ax.axhline(.03,ls='--',color='#777',label='Frozen limit');ax.set(xlabel='Cells',ylabel='Relative L2 error',title='B  Dry gravity waves');ax.grid(alpha=.2);ax.legend(fontsize=8)
ax=axs[2]
ax.loglog(n,[r['tracer']['error'] for r in a],'o-',label='1st order (FAIL)',color='#c64747')
ax.loglog(n,[r['transport']['error'] for r in b],'s-',label='Limited reconstruction',color='#26834c')
ax.axhline(.25,ls='--',color='#777',label='Frozen limit');ax.set(xlabel='Cells',ylabel='Relative L2 error',title='C  Solid-body tracer (1 turn)');ax.grid(alpha=.2);ax.legend(fontsize=8)
fig.suptitle('Q01 partial validation  |  LIVS radius 1,250 km  |  NOT global climate qualification',fontsize=12,fontweight='bold')
fig.savefig(P/'q01-convergence.png',dpi=150);plt.close(fig)
