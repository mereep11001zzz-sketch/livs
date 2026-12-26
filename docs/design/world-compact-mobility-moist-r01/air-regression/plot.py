"""A/B growth and conservation comparison using actual stored traces."""
from pathlib import Path
import numpy as np,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
d=json.loads((P/'review.json').read_text());r=d['cases'];z=np.load(P/'traces.npz')
colors={'stable':'#2c7bb6','neutral':'#6a6a6a','unstable':'#d95f02'}
fig,ax=plt.subplots(2,2,figsize=(12.8,8),layout='constrained')
for row in r:
    if row['duration']==180:
        t=z[row['key']+'_series'];c=colors[row['label']]
        ax[0,0].plot(t[:,0],t[:,2],lw=2.5,color=c,label='B '+row['label'])
        ax[0,0].scatter(180,row['A_mode_end'],facecolor='none',edgecolor=c,s=100,lw=2)
        ax[0,1].plot(t[:,0],t[:,1],lw=2.5,color=c,label=row['label'])
ax[0,0].axhline(1,color='0.7',lw=1)
ax[0,0].set(title='180 s mode response: A end marker and B replay',xlabel='Physical time (s)',ylabel='Initial-mode amplitude ratio');ax[0,0].legend();ax[0,0].grid(alpha=.2)
ax[0,1].set(title='Actual vertical gas velocity',xlabel='Physical time (s)',ylabel='RMS w (m/s)');ax[0,1].legend();ax[0,1].grid(alpha=.2)
s=sorted([row for row in r if row['duration']==54 and (row['nz'],row['dt']) in [(12,.09),(24,.045),(48,.0225)]],key=lambda row:row['nz'])
ax[1,0].plot([2400/row['nz'] for row in s],[row['mode_end'] for row in s],color='#d95f02',marker='o',lw=2,label='B')
ax[1,0].scatter([2400/row['nz'] for row in s],[row['A_mode_end'] for row in s],edgecolor='#224466',facecolor='none',s=100,lw=2,label='A')
ax[1,0].invert_xaxis();ax[1,0].set(title='200m → 100m → 50m, same domain at 54 s',xlabel='Grid spacing (m)',ylabel='Initial-mode amplitude ratio');ax[1,0].legend();ax[1,0].grid(alpha=.2)
labels=[f"{row['label'][:3]}\n{row['nz']}×{row['nx']}\n{row['duration']}s\n{row['dt']}s dt" for row in r];xs=np.arange(len(r))
ax[1,1].bar(xs,[row['A_relative_boundary_failure'] for row in r],color='#bb5500',width=.5,label='A wall nonzero diagnostic')
ax[1,1].scatter(xs,[row['worst_ledger'][-1] for row in r],color='#286790',s=42,marker='D',label='B wall exact zero',zorder=3)
ax[1,1].axhline(1e-10,color='0.4',ls='--',label='Predeclared tolerance')
ax[1,1].set_ylim(-1e-9,2.2e-8);ax[1,1].set_xticks(xs,labels,fontsize=8);ax[1,1].set(title='B wall diagnostic exactly 0 in all 7 cases',ylabel='Max absolute wall flux (native component units)');ax[1,1].legend(fontsize=8,loc='upper left');ax[1,1].grid(axis='y',alpha=.2)
fig.suptitle('LIVS WORLD125 | exact B wall revision: long-time and fine-grid regression',fontsize=14,fontweight='bold')
fig.savefig(P/'LIVS-WORLD125-air-regression.png',dpi=145)
