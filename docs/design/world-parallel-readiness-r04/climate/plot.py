from pathlib import Path
import json,matplotlib.pyplot as plt,numpy as np
P=Path(__file__).parent;J=lambda n:json.loads((P/n).read_text())
r=J('DYNAMIC-RESULTS.json');a=J('AFFINE-RESULTS.json');f=J('FV-RESULTS.json');pv=J('PV-DIAGNOSTIC.json')
fig,axs=plt.subplots(1,3,figsize=(12,4))
for k in ['height','velocity','pv']:
 axs[0].loglog([x['cells'] for x in r['runs'][:3]],[100*x['moving'][k+'_relative'] for x in r['runs'][:3]],'o-',label=k)
axs[0].set(xlabel='sphere cells',ylabel='relative L2 (%)',title='Moving tilted flow');axs[0].legend()
for h,n in [(r,'baseline'),(a,'affine face'),(f,'FV pressure')]:
 axs[1].loglog([x['cells'] for x in h['runs'][:3]],[100*x['steady']['pv_relative'] for x in h['runs'][:3]],'o-',label=n)
axs[1].set(xlabel='sphere cells',title='Steady PV convergence failure',ylabel='relative L2 (%)');axs[1].legend(fontsize=8)
axs[2].loglog([x['cells'] for x in pv['rows']],[100*x['initial_curl_rel'] for x in pv['rows']],'o-',label='initial discrete PV')
axs[2].loglog([x['cells'] for x in pv['rows']],[100*x['total']['error_relative'] for x in pv['rows']],'o-',label='after dynamics')
axs[2].set(xlabel='sphere cells',title='PV error develops during integration',ylabel='relative L2 (%)');axs[2].legend(fontsize=8)
for ax in axs:ax.grid(alpha=.3)
fig.suptitle('LIVS R04 | rotating shallow-water diagnostics — not global climate qualification');fig.tight_layout();fig.savefig(P/'r04-climate.png',dpi=125)
