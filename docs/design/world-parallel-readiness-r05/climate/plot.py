import json,pathlib,matplotlib.pyplot as plt,numpy as np
P=pathlib.Path(__file__).resolve().parent;R=P.parents[1]/'parallel-r04';J=lambda p:json.loads(p.read_text())
d=[J(R/'climate/DYNAMIC-RESULTS.json'),J(P/'ENERGY-ADJOINT-RESULTS.json'),J(P/'PV-CONSTRAINED-RESULTS.json')]
long=J(P/'LONG-TIME-RESULTS.json')
labels=['R04 baseline','Energy adjoint','PV constrained (global)'];methods=['base_r04','dynamics_energy','dynamics_pv']
f,ax=plt.subplots(1,3,figsize=(12,4))
for j,o in enumerate(d):
 r=o['runs'][:3]
 ax[0].loglog([a['cells'] for a in r],[100*a['steady']['pv_relative'] for a in r],'o-',label=labels[j])
 ax[1].loglog([a['cells'] for a in r],[a['moving']['energy_relative'] for a in r],'o-',label=labels[j])
x=np.arange(2);w=.24
for j,n in enumerate(methods):
 r=[a for a in long['runs'] if a['method']==n and a['level']==4]
 ax[2].bar(x+(j-1)*w,[100*a['height_relative'] for a in r],w,label=labels[j])
ax[2].axhline(2.5,color='k',ls='--',label='R04 short gate')
ax[0].set(title='Short steady PV',ylabel='L2 error (%)',xlabel='cells');ax[1].set(title='Short energy drift',ylabel='max relative drift',xlabel='cells');ax[2].set(title='10x-time height sensitivity',ylabel='L2 error (%)',xticks=x,xticklabels=['moving','steady'])
for a in ax:a.grid(alpha=.2);a.legend(fontsize=7)
f.suptitle('LIVS R05 | Structural diagnostics; global repair is NOT production');f.tight_layout();f.savefig(P/'r05-climate.png',dpi=130)
