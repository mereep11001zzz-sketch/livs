import json
from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
P=Path(__file__).parent
native={j['h']:j for p in (P/'w127-baseline').glob('*.json') for j in [json.loads(p.read_text())]}
projected={j['h']:j for p in P.glob('muscl-projected-*.json') for j in [json.loads(p.read_text())]}
sb={j['h']:j for p in P.glob('superbee-native-*.json') for j in [json.loads(p.read_text())]}
fig,axs=plt.subplots(2,2,figsize=(12,7),layout='constrained')
for ax,k,label in zip(axs.flat[:3],['net','cond','evap'],['Net condensation','Gross condensation residual','Gross evaporation residual']):
    for data,name,mark in [(native,'W127 MC native','o'),(projected,'MC common 25m projection','s'),(sb,'Superbee native sensitivity','^')]:
        if not data:continue
        hs=sorted(data);ax.plot(hs,[data[h][k] for h in hs],marker=mark,label=name)
    half=P/'muscl-native-50-0.0075.json'
    if half.exists():ax.scatter([50],[json.loads(half.read_text())[k]],label='MC 50m half dt',marker='D',c='black')
    ax.set(xlabel='Grid spacing (m)',ylabel='kg/m',title=label,xticks=[50,100,200]);ax.grid(alpha=.25)
    if k=='net':ax.legend(fontsize=8)
ax=axs.flat[3]
contact=[json.loads((P/f'contact-{m}-200.json').read_text()) for m in ['donor','muscl','superbee'] if (P/f'contact-{m}-200.json').exists()]
ax.bar([j['method'] for j in contact],[-j['net'] for j in contact],color=['#4b728f','#2b937a','#db8651'][:len(contact)])
ax.axhline(-contact[0]['exact_mixed_net'],linestyle='--',c='black',label='Exact cell-average equilibrium')
ax.axhline(0,c='gray',label='Exact unmixed (zero)')
ax.set(title='Euler contact: artificial net evaporation',ylabel='kg/m');ax.legend(fontsize=8)
fig.suptitle('WORLD128: matched 14.4 s, isolated grid and phase sensitivity\nConservation is not physical phase convergence',fontweight='bold')
fig.savefig(P/'LIVS-WORLD128-moist.png',dpi=165)
