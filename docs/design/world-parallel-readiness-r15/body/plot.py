import pathlib,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=pathlib.Path(__file__).parent
fig,axs=plt.subplots(3,1,figsize=(12,11),layout='constrained')
for case,style in [('route','--'),('near',':'),('near-load','-')]:
 for n in [120,240,480]:
  p=D/f'R15-{case}-{n}.json'
  if not p.exists():continue
  r=json.loads(p.read_text());t0=0.;t=[];h=[]
  for ph in r['phases']:
   for row in ph['history']:t.append(t0+(row['k']+1)*ph['duration_s']/n);h.append(row)
   t0+=ph['duration_s']
  x=np.array([row['q'] for row in h]);f=np.array([row['normal_force_N'] for row in h]);v=np.array([row['v'] for row in h]);label=f'{case} {n}'
  if len(t):
   axs[0].plot(t,f[:,0],style,label=label);axs[1].plot(t,x[:,7]-.04,style,label=label);axs[2].plot(t,np.max(abs(v),axis=1),style,label=label)
axs[0].set_ylabel('New-foot normal reaction [N]');axs[1].set_ylabel('Old-foot bottom above floor [m]');axs[2].set_ylabel('Maximum component speed [m/s]');axs[2].set_xlabel('Elapsed physical time [s]');axs[2].axhline(.001,color='k',lw=1,label='terminal threshold');axs[2].set_yscale('log')
for a in axs:a.legend(fontsize=8,ncol=2);a.grid(alpha=.25)
fig.suptitle('R15 continued reduced rigid-body contact; no measured human inputs')
fig.savefig(D/'r15-transfer.png',dpi=150)
fig,axs=plt.subplots(4,1,figsize=(12,12),layout='constrained')
for n in [120,240,480]:
 paths=[D/f'R15-near-load-{n}.json',D/f'R15-release-320-{n}.json',D/f'R15-anchor-{n}.json']
 if not all(p.exists() for p in paths):continue
 r,s,u=[json.loads(p.read_text()) for p in paths];phases=[]
 for ph in r['phases']:
  phases.append(ph)
  if ph['name']=='transfer':break
 phases+=s['phases']+u['phases'];t0=0.;ts=[];rows=[]
 for ph in phases:
  for row in ph['history']:ts.append(t0+(row['k']+1)*ph['duration_s']/n);rows.append(row)
  t0+=ph['duration_s']
 q=np.array([h['q'] for h in rows]);v=np.array([h['v'] for h in rows]);ff=np.array([h['normal_force_N'] for h in rows])
 axs[0].plot(ts,ff[:,0],label=f'{n} new');axs[0].plot(ts,ff[:,1],ls='--',label=f'{n} old')
 axs[1].plot(ts,q[:,4]-.04,label=f'{n} new');axs[1].plot(ts,q[:,7]-.04,ls='--',label=f'{n} old')
 axs[2].plot(ts,q[:,6],label=f'{n} old');axs[3].plot(ts,np.maximum(np.max(abs(v),axis=1),1e-12),label=str(n))
axs[0].set_ylabel('Normal reaction [N]');axs[1].set_ylabel('Foot bottom height [m]');axs[2].set_ylabel('Old ankle x [m]');axs[3].set_ylabel('Max speed [m/s]');axs[3].set_xlabel('Physical time [s]');axs[3].set_yscale('log');axs[3].axhline(.001,color='k',ls=':',label='terminal threshold')
for a in axs:a.grid(alpha=.25);a.legend(fontsize=8,ncol=3)
fig.suptitle('R15 actual continuous step-down chain from R14 terminal / reduced model only')
fig.savefig(D/'r15-stepdown-chain.png',dpi=150)
