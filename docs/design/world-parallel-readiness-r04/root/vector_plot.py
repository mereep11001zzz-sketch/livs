import json,pathlib,matplotlib.pyplot as plt,numpy as np
P=pathlib.Path(__file__).parent;r=json.loads((P/'VECTOR-BRIDGE.json').read_text())['results']
n=[x['source_cells'] for x in r];f,ax=plt.subplots(1,2,figsize=(10,4.5))
for k,l,style in [('velocity_l2_relative','Cartesian','o-'),('projected_velocity_l2_relative','Tangent projected','s-'),('naive_local_basis_l2_relative','Naive local components','^-')]:
 ax[0].loglog(n,[x[k]*100 for x in r],style,label=l)
ax[0].set(title='Velocity shape error',xlabel='source cells',ylabel='relative L2 (%)');ax[0].grid(True,which='both',alpha=.3);ax[0].legend()
a=np.arange(3);m=[x['velocity_mixing_relative_energy_loss']*100 for x in r];pr=[x['projection_extra_relative_energy_loss']*100 for x in r]
ax[1].bar(a,m,label='mixing loss');ax[1].bar(a,pr,bottom=m,label='projection loss');ax[1].set(xticks=a,xticklabels=n,ylabel='relative KE loss (%)',xlabel='source cells',title='Conservation not automatic after projection');ax[1].legend()
f.suptitle('LIVS R04 | Vector remap diagnostics only — no momentum qualification');f.tight_layout();f.savefig(P/'vector-bridge.png',dpi=130)
