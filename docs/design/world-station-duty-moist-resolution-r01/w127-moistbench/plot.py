from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent
r=json.loads((P/'results.json').read_text())['rows']; q=np.load(P/'profiles.npz')
plt.style.use('seaborn-v0_8-whitegrid')
fig,axs=plt.subplots(2,2,figsize=(13,8),layout='constrained')
for scheme,color in [('upwind','#c65a35'),('muscl','#147d8c')]:
 for case,ax in [('wet_contact',axs[0,0]),('wet_smooth',axs[0,1])]:
  a=sorted([x for x in r if x['case']==case and x['scheme']==scheme and x['dt_s']==.3],key=lambda x:x['dx_m'],reverse=True)
  ax.plot([x['dx_m'] for x in a],[x['numerical_condensation_kg_m2'] for x in a],'o-',label=scheme.upper(),color=color,lw=2)
  if scheme=='muscl':
   ax.plot([x['dx_m'] for x in a],[x['averaging_condensation_kg_m2'] for x in a],'s--',label='Exact cell averaging',color='#6e7580',lw=1.5)
  ax.set(xlabel='Grid spacing (m)',ylabel='Artificial condensation (kg/m²)',title='Wet contact (sharp)' if case=='wet_contact' else 'Wet smooth field')
  ax.set_xticks([200,100,50]);ax.invert_xaxis() if not ax.xaxis_inverted() else None
  ax.legend()
for scheme,color in [('exact','#273647'),('upwind','#c65a35'),('muscl','#147d8c')]:
 v=q[f'wet_contact_50_{scheme}'];x=(np.arange(len(v))+.5)*50
 axs[1,0].step(x,v,where='mid',label=scheme.upper(),color=color,lw=2,linestyle='--' if scheme=='exact' else '-')
axs[1,0].set(xlabel='Periodic distance (m)',ylabel='Warm-endmember fraction',title='Contact profile: 50 m, 14.4 s, dt=0.3 s');axs[1,0].legend()
for s,c in [('upwind','#c65a35'),('muscl','#147d8c')]:
 for dt,ls in [(0.6,'--'),(.3,'-')]:
  a=sorted([x for x in r if x['case']=='dry_smooth' and x['scheme']==s and x['dt_s']==dt],key=lambda x:x['dx_m'])
  axs[1,1].plot([x['dx_m'] for x in a],[x['theta_L1'] for x in a],'o',ls=ls,color=c,label=f'{s.upper()}, dt={dt}s')
axs[1,1].invert_xaxis();axs[1,1].set(xlabel='Grid spacing (m)',ylabel='Mean absolute fraction error',title='No-phase analytical transport: phase = 0');axs[1,1].set_xticks([200,100,50]);axs[1,1].legend()
fig.suptitle('LIVS WORLD127 | Independent mixing diagnostic (prescribed motion; not Euler)',fontsize=16)
fig.savefig(P/'WORLD127-mixing-diagnostic.png',dpi=160)
