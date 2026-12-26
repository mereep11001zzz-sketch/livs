import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt,json,numpy as np
from pathlib import Path
P=Path(__file__).parent
r={(x['case'],x['dx_m'],x['dt_s'],x['scheme']):x for x in json.loads((P/'results.json').read_text())['rows']}
fig,axes=plt.subplots(2,2,figsize=(11,7),layout='constrained')
colors=['#6b7280','#2978b5','#1d927b']
for col,case in enumerate(['wet_contact','wet_smooth']):
 ax=axes[0,col]; xs=np.arange(3)
 for k,(s,c) in enumerate(zip(['upwind','muscl','retained'],colors)):
  v=[r[case,dx,.3,s] for dx in (200,100,50)]
  ax.bar(xs+(k-1)*.24,[x['gross_cond_kg_m2'] for x in v],.22,color=c,label=s)
  ax.bar(xs+(k-1)*.24,[-x['gross_evap_kg_m2'] for x in v],.22,color=c,alpha=.48,hatch='//')
 ax.axhline(0,color='black',linewidth=.7);ax.set_xticks(xs,['200','100','50']);ax.set_ylabel('kg/m² cross-section');ax.set_xlabel('Coarse cell width (m)')
 ax.set_title(('Sharp saturated contact' if col==0 else 'Smooth moist field')+' — cond (+) / evap (−)')
 ax.legend(loc='upper right',fontsize=8)
 ax=axes[1,col]
 for s,c in zip(['upwind','muscl','retained'],colors):
  for dt,mk,ls in [(.6,'s','--'),(.3,'o','-')]:
   # max error floor shown explicitly at 1e-14
   y=[max(1e-14,abs(r[case,dx,dt,s]['final_vapor_error_kg_m2'])) for dx in (200,100,50)]
   ax.plot([200,100,50],y,ls=ls,marker=mk,color=c,label=f'{s} dt={dt}s')
 ax.set_yscale('log');ax.set_xscale('log');ax.set_xticks([50,100,200],['50','100','200']);ax.invert_xaxis();ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter());ax.set_ylabel('|vapor inventory error| (kg/m²)');ax.set_xlabel('Coarse cell width (m)');ax.set_title('Total error vs exact phase inventory (floor 1e−14)')
 ax.grid(alpha=.2,which='both');ax.legend(fontsize=7,ncol=2)
fig.suptitle('WORLD128 | Prescribed translation, no physical diffusion\nGross phase source and retained-state overlap diagnostic (not full Euler)',fontsize=15)
fig.savefig(P/'LIVS-WORLD128-subcell.png',dpi=170)
