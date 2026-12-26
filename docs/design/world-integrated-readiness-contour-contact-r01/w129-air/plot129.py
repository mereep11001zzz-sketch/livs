import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
p=Path(__file__).parent;r=json.loads((p/'results.json').read_text());d=json.loads((p/'endpoint.json').read_text())['rows']
fig,axs=plt.subplots(2,2,figsize=(12,8),layout='constrained')
colors={'donor':'#B96E43','MC':'#377CBC','retained':'#14846D'}
for scheme in colors:
 a=sorted([q for q in r if q['kind']=='wet' and q['velocity']==20 and q['scheme']==scheme and abs(q['dt']-.06*q['h']/200)<1e-8],key=lambda q:q['h'])
 axs[0,0].plot([q['h'] for q in a],[max(abs(q['true_vapor_error']),1e-15) for q in a],'-o',label=scheme,color=colors[scheme])
 axs[0,1].plot([q['h'] for q in a],[max(q['pressure_max'],1e-15) for q in a],'-o',label=scheme,color=colors[scheme])
 if scheme!='retained':
  axs[1,0].plot([q['h'] for q in a],[q['gross_cond'] for q in a],'-o',label=scheme+' condensation',color=colors[scheme])
  axs[1,0].plot([q['h'] for q in a],[q['gross_evap'] for q in a],'--s',label=scheme+' evaporation',color=colors[scheme])
for ax in axs[0,:]:ax.set_yscale('log');ax.set_xticks([50,100,200]);ax.set_xlabel('Grid spacing (m)');ax.legend()
axs[0,0].set_title('A. Error vs unmixed vapor inventory');axs[0,0].set_ylabel('Absolute error (kg/m², log)')
axs[0,1].set_title('B. Max pressure contact disturbance');axs[0,1].set_ylabel('Max error (Pa, log)')
axs[1,0].set_title('C. Fixed-cell phase residual ledger');axs[1,0].set_xlabel('Grid spacing (m)');axs[1,0].set_ylabel('Gross phase (kg/m²)');axs[1,0].set_xticks([50,100,200]);axs[1,0].legend(fontsize=8)
a=[q for q in d if q['stage']=='final'];x=np.arange(len(a));axs[1,1].bar(x-.18,[q['average_net_vapor'] for q in a],.36,label='EOS on exact averaged 50m state',color='#8246A2');axs[1,1].bar(x+.18,[q['dynamic_net_vapor'] for q in a],.36,label='Actual coarse minus projected mean',color='#C99A34');axs[1,1].set_xticks(x,[q['grid'] for q in a]);axs[1,1].set_xlabel('Grid spacing (m)');axs[1,1].set_ylabel('Net vapor excess (kg/m depth)');axs[1,1].set_title('D. W128 endpoint decomposition only');axs[1,1].legend(fontsize=8)
for ax in axs.ravel():ax.grid(alpha=.17)
fig.suptitle('WORLD129 • moist material contact | contact-only ALE branch, not full Euler',fontsize=15)
fig.savefig(p/'LIVS-WORLD129-moist.png',dpi=150)
