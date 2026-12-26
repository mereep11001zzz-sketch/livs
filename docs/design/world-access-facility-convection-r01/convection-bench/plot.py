from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent
s=json.loads((P/'review.json').read_text()); a=np.load(P/'traces.npz')
old=json.loads((P.parent/'w123-air-column'/'review.json').read_text())
# source W123 diagnostics are embedded in review check, also top-level trajectories.
od=old['diagnostic_trajectories']; names=['stable','neutral','unstable']
colors=['#2976af','#687789','#da713c']
fig,axes=plt.subplots(2,2,figsize=(11.8,8.4),dpi=170)
fig.patch.set_facecolor('#f5f7fa')
for ax in axes.flat:
    ax.set_facecolor('#f5f7fa');ax.grid(alpha=.18);ax.spines[['top','right']].set_visible(False)
fig.suptitle('WORLD124  |  Independent dry stratification benchmark',fontsize=17,fontweight='bold',x=.08,ha='left',y=.982)
fig.text(.08,.925,'Linear Boussinesq velocity and buoyancy fields · no forcing · not a compressible climate solver',fontsize=10,color='#526675')
ax=axes[0,0]
for n,c in zip(names,colors):
    t=a['time_'+n];ser=a['series_'+n]
    ax.plot(t,ser[:,0],lw=2.2,c=c,label=n.capitalize());ax.plot(t[::30],a['analytic_'+n][::30],ls='',marker='.',ms=3,c='black',alpha=.65)
ax.axvline(54,color='#8094a4',ls=':',lw=1.2);ax.axhline(0,c='#a6b2ba',lw=.7)
ax.set(title='A · Actual mode response',xlabel='Time (s)',ylabel='Signed vertical velocity / initial mode')
ax.legend(frameon=False,fontsize=9,loc='upper left')
ax.text(65,.22,'54 s',fontsize=9,color='#526675');ax.text(.05,.03,'dots: analytic solution',transform=ax.transAxes,ha='left',fontsize=9,color='#526675')
ax=axes[0,1]
x=np.arange(3);actual=[s['summary'][n]['RMS_w_54'] for n in names];prev=[next(q['rms_w_end'] for q in od if q['name']==n) for n in names]
ax.bar(x-.18,prev,.36,color='#aab6c1',label='W123 Rusanov gas')
ax.bar(x+.18,actual,.36,color=colors,label='W124 linear benchmark')
ax.axhline(.3,c='#536575',ls=':',lw=1)
for i in range(3):
    ax.text(i-.18,prev[i]+.01,f'{prev[i]:.3f}',ha='center',fontsize=8)
    ax.text(i+.18,actual[i]+.01,f'{actual[i]:.3f}',ha='center',fontsize=8)
ax.set(xticks=x,xticklabels=[n.capitalize() for n in names],ylim=(0,.39),ylabel='RMS vertical velocity (m/s)',title='B · Identical wavelength and 54 s duration')
ax.legend(frameon=False,fontsize=8,loc='upper left')
ax=axes[1,0]
t=a['time_unstable'];ser=a['series_unstable']; ax.plot(t,ser[:,3],label='Kinetic',c='#da713c',lw=2);ax.plot(t,ser[:,4],label='Signed buoyancy potential',c='#2c8292',lw=2);ax.plot(t,ser[:,5],label='Total',c='#4a5262',lw=1.8,ls='--')
ax.set(title='C · Unstable motion: energy exchange',ylabel='Mean energy per mass (J/kg)',xlabel='Time (s)');ax.legend(frameon=False,fontsize=8,loc='upper left')
ax=axes[1,1]
sp=s['spatial'];te=s['temporal'];x1=np.arange(len(sp));x2=np.arange(len(te));
ax.semilogy(x1,[q['modal_max_error'] for q in sp],label='Grid spacing halved',c='#2976af',marker='o')
ax.semilogy(x2,[q['modal_max_error'] for q in te],label='Time step halved',c='#da713c',marker='s')
ax.set(title='D · Independent convergence',xlabel='Refinement level',ylabel='Maximum normalized mode error',xticks=[0,1,2,3])
ax.legend(frameon=False,fontsize=9)
fig.text(.08,.025,'Comparison B is a diagnostic, not equivalence of the gas and linear incompressible equations.',fontsize=9,color='#526675')
fig.tight_layout(rect=(.06,.055,.98,.89))
fig.savefig(P/'WORLD124-convection-bench.png',bbox_inches='tight',dpi=170)
