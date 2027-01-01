import pathlib,json,matplotlib.pyplot as plt,numpy as np
D=pathlib.Path(__file__).resolve().parent;R=json.load(open(D/'R13-CANDIDATES.json'));C=json.load(open(D/'R13-CENTER-CONTROL.json'));I=json.load(open(D/'R13-ISOLATED-RELEASE.json'));T=json.load(open(D/'R13-CENTERED-FIXTURE.json'));fig,ax=plt.subplots(2,2,figsize=(12,8))
for r in R['results']:
 if r['plan']!='r12' or r['correction_limit_N']!=0:continue
 t0=0.;tt=[];F=[]
 for p in r['phases']:
  dt=p['duration_s']/r['steps'];tt.extend([t0+(h['k']+1)*dt for h in p['history']]);F.extend([h['normal_force_N'][0] for h in p['history']]);t0+=p['duration_s']
 ax[0,0].plot(tt,F,label=str(r['steps']))
for data,axis,label in [(C,ax[0,1],'center transition'),(I,ax[1,0],'isolate clearance/brake'),(T,ax[1,1],'precentered fixture')]:
 sel=data.get('selected',{'plan':'precentered-fixture','correction_limit_N':data.get('selected_limit_N',0)})
 for r in data['results']:
  if r['plan']!=sel['plan'] or r['correction_limit_N']!=sel['correction_limit_N']:continue
  t0=0;time=[];gaps=[]
  for p in r['phases']:
   dt=p['duration_s']/r['steps'];time.extend([t0+(h['k']+1)*dt for h in p['history']]);gaps.extend([h['gaps_m'][0]*1000 for h in p['history']]);t0+=p['duration_s']
  axis.plot(time,gaps,label=str(r['steps']))
 axis.set(title=label,ylabel='new sole gap (mm)');axis.axhline(0,color='gray',lw=.6)
if (D/'R13-FORWARD-FIXTURE.json').exists():
 W=json.load(open(D/'R13-FORWARD-FIXTURE.json'))
 for r in W['results']:
  t0=0.;tt=[];gg=[]
  for p in r['phases']:
   dt=p['duration_s']/r['steps'];tt.extend([t0+(h['k']+1)*dt for h in p['history']]);gg.extend([h['gaps_m'][0]*1000 for h in p['history']]);t0+=p['duration_s']
  ax[1,1].plot(tt,gg,'--',label=f'forward {r["steps"]}')
ax[0,0].set(title='R12 same control negative',ylabel='new foot normal (N)')
for a in ax.flat:a.set(xlabel='accepted local simulation time (s)');a.legend();a.grid(alpha=.2)
fig.suptitle('R13 support transition, geometry unchanged; only accepted time shown');fig.tight_layout();fig.savefig(D/'r13-sole-support-comparison.png',dpi=140)
