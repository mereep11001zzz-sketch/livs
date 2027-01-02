import pathlib,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=pathlib.Path(__file__).parent;fig,axs=plt.subplots(4,1,figsize=(12,12),layout='constrained')
for n in (120,240,480):
 f=D/f'R18-strict-{n}.json'
 if not f.exists():continue
 r=json.load(open(f));ts=[];rows=[];t0=0
 for p in r['phases']:
  for h in p['history']:rows.append(h);ts.append(t0+(h['k']+1)*p['duration_s']/n)
  t0+=p['duration_s']
 q=np.array([h['q'] for h in rows]);ff=np.array([h['normal_force_N'] for h in rows]);hand=np.array([h['hand_center_m'] for h in rows]);axs[0].plot(ts,ff[:,0],label=f'{n} new foot');axs[0].plot(ts,ff[:,1],ls='--',label=f'{n} old foot');axs[1].plot(ts,ff[:,2],label=str(n));axs[2].plot(ts,hand[:,1]-.02-.7,label=str(n));axs[3].plot(ts,q[:,9],label=f'{n} shoulder');axs[3].plot(ts,q[:,10],ls='--',label=f'{n} elbow')
axs[0].set_ylabel('Foot reactions [N]');axs[1].set_ylabel('Palm reaction [N]');axs[2].set_ylabel('Palm bottom vs top [m]');axs[2].axhline(0,color='k',ls=':');axs[3].set_ylabel('Arm angles [rad]');axs[3].set_xlabel('Model physical time [s]')
for a in axs:a.legend(fontsize=8,ncol=3);a.grid(alpha=.25)
fig.suptitle('R18 massful arm/palm and coupled three-contact reaction: reduced model')
fig.savefig(D/'r18-palm-contact.png',dpi=150)
