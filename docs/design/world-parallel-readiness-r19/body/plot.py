import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt,numpy as np,json,pathlib
import sys
case=sys.argv[1] if len(sys.argv)>1 else 'selected'
D=pathlib.Path(__file__).parent;fig,ax=plt.subplots(3,1,figsize=(9,9),sharex=True)
for n in (120,240,480):
 f=D/f'R19-{case}-{n}.json'
 if not f.exists():continue
 r=json.load(open(f));T=[];h=[];t=0
 for ph in r['phases']:
  dt=ph['duration_s']/n
  T.extend(t+dt*np.arange(1,len(ph['history'])+1));h+=ph['history'];t+=ph['duration_s']
 ax[0].plot(T,[x['q'][13] for x in h],label=str(n));ax[1].plot(T,[x['actual_gap_min_m']*1000 for x in h],label=str(n));ax[2].plot(T,[x['forces'][2][1] for x in h],label=str(n))
for a,l in zip(ax,['Independent wrist angle (rad)','Lowest palm corner gap (mm)','Palm normal reaction (N)']):
 a.set_ylabel(l);a.grid(alpha=.2);a.legend()
for t in np.arange(2.4,16.8,2.4):
 for a in ax:a.axvline(t,color='gray',alpha=.3)
ax[-1].set_xlabel('Physical model time (s)');fig.suptitle('R19 '+case+': hypothetical 14-DoF articulated body / four-corner palm contact');fig.tight_layout();fig.savefig(D/f'r19-wrist-palm-{case}.png',dpi=145)
