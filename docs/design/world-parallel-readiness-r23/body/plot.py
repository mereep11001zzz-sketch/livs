import pathlib,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=pathlib.Path(__file__).parent;fig,ax=plt.subplots(3,1,figsize=(10,9),sharex=True)
for n in (120,240,480):
 f=D/f'R23-raised-{n}.json'
 if not f.exists():continue
 r=json.load(open(f));t=0;T=[];h=[]
 for ph in r['phases']:
  dt=ph['duration_s']/n;T.extend(t+dt*np.arange(1,1+len(ph['history'])));h+=ph['history'];t+=ph['duration_s']
 ax[0].plot(T,[x['forces'][2][1] for x in h],label=str(n));ax[1].plot(T,[sum(x['forces'][i][1] for i in (0,1)) for x in h],label=str(n));ax[2].plot(T,[sum(x['forces'][i][1] for i in (0,1,2)) for x in h],label=str(n))
for a,l in zip(ax,['Palm normal (N)','Both feet normal (N)','Total external normal (N)']):
 a.set_ylabel(l);a.grid(alpha=.2);a.legend()
ax[0].axhline(12,color='red',ls='--');ax[-1].axhline(313.92,color='black',ls=':');ax[-1].set_xlabel('Physical time (s)');fig.suptitle('R23 raised tabletop: actual body normal load redistribution');fig.tight_layout();fig.savefig(D/'r23-body-load-transfer.png',dpi=150)
fig,ax=plt.subplots(2,2,figsize=(10,7))
for case,n in [('raised',480),('raised',240),('lower-near',120)]:
 p=D/f'LOAD-{case}-{n}.json'
 if not p.exists():continue
 r=json.load(open(p));h=r['holds'];x=[i['palm_N'] for i in h];label=f'{case} {n}'
 ax[0,0].plot(x,[i['feet_N'] for i in h],'o-',label=label);ax[0,1].plot(x,[i['arm_wrist_force_N'][1] for i in h],'o-',label=label);ax[1,0].plot(x,[i['arm_wrist_moment_Nm'][0] for i in h],'o-',label=label);ax[1,1].plot(x,[i['arm_shoulder_moment_Nm'][2] for i in h],'o-',label=label)
for a,l in zip(ax.ravel(),['Feet y reaction (N)','Parent-on-palm y (N)','Wrist moment x (Nm)','Shoulder moment z (Nm)']):
 a.set_xlabel('Actual palm normal (N)');a.set_ylabel(l);a.grid(alpha=.2);a.legend(fontsize=8)
fig.suptitle('R23 sampled internal joint wrench ledger, not muscle capacity');fig.tight_layout();fig.savefig(D/'r23-joint-wrench-comparison.png',dpi=160)
