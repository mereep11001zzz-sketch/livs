import pathlib,json,matplotlib.pyplot as plt,numpy as np
D=pathlib.Path(__file__).resolve().parent;data={}
for label,fn,glob in [('base','R14-CANDIDATES.json','R14-RUN-*.json'),('tracked','R14-TRACKED.json','R14-TRACKED-RUN-*.json'),('scaled','R14-SCALED.json','R14-SCALED-[0-9]*.json'),('normalized','R14-NORMALIZED.json','R14-NORMALIZED-[0-9]*.json')]:
 f=D/fn;data[label]=json.load(open(f))['results'] if f.exists() else [json.load(open(p)) for p in sorted(D.glob(glob))]
fig,ax=plt.subplots(2,2,figsize=(12,8));
for label,rows in data.items():
 for n in [120,240,480]:
  rr=[r for r in rows if r['steps']==n and r.get('start_kind')=='center'];
  if not rr:continue
  r=max(rr,key=lambda z:(z.get('terminal_hold_pass',False),z['completed'],len(z['phases']),sum(p['accepted_steps']/z['steps'] for p in z['phases'])));t0=0;tt=[];gap=[];force=[];speed=[];xx=[]
  for p in r['phases']:
   dt=p['duration_s']/n;tt.extend(t0+np.arange(1,len(p['history'])+1)*dt);gap.extend([h['gaps_m'][0]*1000 for h in p['history']]);force.extend([h['normal_force_N'][0] for h in p['history']]);speed.extend([max(abs(x) for x in h['v'])*1000 for h in p['history']]);xx.extend([h['q'][3]*1000 for h in p['history']]);t0+=p['duration_s']
  tag=f'{label} {n}';style='-' if label in ['tracked','normalized'] else ':' if label=='scaled' else '--';ax[0,0].plot(tt,xx,style,label=tag);ax[0,1].plot(tt,gap,style,label=tag);ax[1,0].plot(tt,force,style,label=tag);ax[1,1].plot(tt,np.maximum(speed,1e-8),style,label=tag)
ax[0,0].set(ylabel='new ankle x (mm)',title='Actual slide and lift trajectory');ax[0,1].set(ylabel='sole gap (mm)',title='Actual clearance');ax[1,0].set(ylabel='new foot normal (N)',title='Load release');ax[1,1].set(ylabel='max speed (mm/s)',yscale='log',title='Terminal stop negative/positive');ax[1,1].axhline(1,color='k',linestyle=':',label='stop criterion')
for a in ax.flat:a.set(xlabel='local integration time (s)');a.grid(alpha=.2);a.legend(fontsize=7)
fig.suptitle('R14 exact R13 center-state bridge — force constrained trajectory, not real body');fig.tight_layout();fig.savefig(D/'r14-bridge-and-terminal.png',dpi=140)
