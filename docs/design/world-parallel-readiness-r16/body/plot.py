import pathlib,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=pathlib.Path(__file__).parent;fig,axs=plt.subplots(4,1,figsize=(12,12),layout='constrained')
for n in (120,240,480):
 a=D/f'R16-robust-step-{n}.json';b=D/f'R16-reciprocal-{n}.json'
 if not a.exists():continue
 ra=json.load(open(a));ph=ra['phases']+(json.load(open(b))['phases'] if b.exists() else []);rows=[];ts=[];t0=0
 for p in ph:
  for h in p['history']:rows.append(h);ts.append(t0+(h['k']+1)*p['duration_s']/n)
  t0+=p['duration_s']
 q=np.array([h['q'] for h in rows]);ff=np.array([h['normal_force_N'] for h in rows]);v=np.array([h['v'] for h in rows])
 axs[0].plot(ts,ff[:,0],label=f'{n} new');axs[0].plot(ts,ff[:,1],ls='--',label=f'{n} old');axs[1].plot(ts,q[:,4]-.04,label=f'{n} new');axs[1].plot(ts,q[:,7]-.04,ls='--',label=f'{n} old');axs[2].plot(ts,q[:,5],label=f'{n} new');axs[2].plot(ts,q[:,8],ls='--',label=f'{n} old');axs[3].plot(ts,np.maximum(np.max(abs(v),axis=1),1e-12),label=str(n))
axs[0].set_ylabel('Normal reaction [N]');axs[1].set_ylabel('Foot bottom height [m]');axs[2].set_ylabel('Foot lateral coordinate [m]');axs[3].set_ylabel('Max speed [m/s]');axs[3].set_xlabel('Physical model time [s]');axs[3].set_yscale('log');axs[3].axhline(.001,color='k',ls=':',label='terminal threshold')
for a in axs:a.legend(fontsize=8,ncol=3);a.grid(alpha=.25)
fig.suptitle('R16 load redistribution and reciprocal slow lateral steps (reduced body, not human gait)')
fig.savefig(D/'r16-reciprocal.png',dpi=150)
