import pathlib,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=pathlib.Path(__file__).parent;fig,axs=plt.subplots(4,1,figsize=(12,12),layout='constrained')
for n in (120,240,480):
 paths=[D/f'R17-optimized-fast-0.25-{m}-{n}.json' for m in ('old','new')]
 if not all(p.exists() for p in paths):continue
 phs=sum([json.load(open(p))['phases'] for p in paths],[]);rows=[];ts=[];t0=0
 for p in phs:
  for h in p['history']:rows.append(h);ts.append(t0+(h['k']+1)*p['duration_s']/n)
  t0+=p['duration_s']
 q=np.array([h['q'] for h in rows]);ff=np.array([h['normal_force_N'] for h in rows]);v=np.array([h['v'] for h in rows])
 axs[0].plot(ts,ff[:,0],label=f'{n} new');axs[0].plot(ts,ff[:,1],ls='--',label=f'{n} old');axs[1].plot(ts,q[:,4]-.04,label=f'{n} new');axs[1].plot(ts,q[:,7]-.04,ls='--',label=f'{n} old');axs[2].plot(ts,q[:,5],label=f'{n} new');axs[2].plot(ts,q[:,8],ls='--',label=f'{n} old');axs[3].plot(ts,np.maximum(np.max(abs(v),axis=1),1e-12),label=str(n))
axs[0].set_ylabel('Normal reaction [N]');axs[1].set_ylabel('Foot bottom height [m]');axs[2].set_ylabel('Foot lateral coordinate [m]');axs[3].set_ylabel('Max speed [m/s]');axs[3].set_xlabel('Model physical time [s]');axs[3].set_yscale('log');axs[3].axhline(.001,color='k',ls=':',label='stop threshold')
for a in axs:a.legend(fontsize=8,ncol=3);a.grid(alpha=.25)
fig.suptitle('R17 phase-specific duration: two 8.7s reciprocal steps, reduced model')
fig.savefig(D/'r17-optimized-chain.png',dpi=150)
# candidate comparisons: actual pass gate, not phase name.
s=json.load(open(D/'R17-CHAIN-CHECK.json'));rows=[r for r in s['results'] if r['n']==120 and r['case'].endswith('-old')];rows.sort(key=lambda r:r['time_s']);fig,ax=plt.subplots(figsize=(10,5),layout='constrained');labs=[r['case'].replace('-old','') for r in rows];bars=ax.barh(labs,[r['time_s'] for r in rows],color=['#218c74' if r['pass_'] else '#b33939' for r in rows]);ax.bar_label(bars,fmt='%.2fs');ax.set_xlabel('Model seconds per step (green gate pass, red fail)');ax.grid(axis='x',alpha=.25);fig.savefig(D/'r17-duration-comparison.png',dpi=150)
