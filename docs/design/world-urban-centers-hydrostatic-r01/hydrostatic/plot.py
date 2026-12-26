"""Actual W122 model profiles, force curve and saved oscillation trace; not atmospheric weather."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import hydrostatic as h
P=Path(__file__).resolve().parent
s=h.make();A=h.read(s)
z0=s['x'];trace=np.load(P/'traces.npz')['vertical_oscillation']
review=json.loads((P/'review.json').read_text())
period=next(c['linear_period_s'] for c in review['checks'] if 'small-amplitude period' in c['name'])
fig,axes=plt.subplots(1,3,figsize=(13.5,4.4),layout='constrained')
for C,col,lab in [(A['lower'],'#2867A3','Lower gas'),(A['upper'],'#DF8B33','Upper gas')]:
 p=np.linspace(C['p_top'],C['p_bottom'],150)
 z=C['z_bottom']+h.CP/h.G*C['theta']*((C['p_bottom']/h.P0)**h.KAPPA-(p/h.P0)**h.KAPPA)
 axes[0].plot(p/100,z/1000,color=col,lw=2,label=lab)
axes[0].axhline(z0/1000,ls='--',color='0.4',lw=1,label='Massive piston')
axes[0].plot([A['upper']['p_bottom']/100,A['lower']['p_top']/100],[z0/1000]*2,color='0.15',lw=3)
axes[0].set(xlabel='Pressure (hPa)',ylabel='Height (km)',title='Hydrostatic pressure profile')
axes[0].legend(frameon=False,fontsize=8)
d=np.linspace(-100,100,121)
force=np.array([h.force_at(s['m'],s['theta'],s['H'],s['M'],z0+v) for v in d])
axes[1].plot(d,force/1000,color='#2867A3',lw=2)
axes[1].axhline(0,color='0.5',lw=1);axes[1].axvline(0,color='0.5',lw=1)
axes[1].set(xlabel='Piston displacement (m)',ylabel='Net upward force (kN)',title='Restoring pressure + gravity')
axes[2].plot(trace[:,0],trace[:,1],color='#2867A3',lw=2,label='Actual numerical trace')
axes[2].plot(trace[:,0],trace[0,1]*np.cos(2*np.pi*trace[:,0]/period),'--',color='#DF8B33',lw=1.4,label='Linear reference')
axes[2].set(xlabel='Time (s)',ylabel='Displacement (m)',title='Small-amplitude mechanical period')
axes[2].legend(frameon=False,fontsize=8)
for ax in axes:ax.grid(alpha=.2);ax.spines[['top','right']].set_visible(False)
fig.suptitle('WORLD122 | dry hydrostatic compartments + massive vertical piston',weight='bold',fontsize=14)
fig.savefig(P/'physical-diagnostics.png',dpi=160,metadata={'Software':'LIVS WORLD122'})
