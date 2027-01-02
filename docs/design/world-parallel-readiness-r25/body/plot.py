import json,pathlib,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=pathlib.Path(__file__).parent;n=max(n for n in (120,240,480) if (D/f'R25-move-{n}.json').exists());r=json.load(open(D/f'R25-move-{n}.json'));t=[];H=[];spans=[];start=0.
for p in r['phases']:
 T=p['duration_s'];t.extend(start+T*np.arange(1,len(p['history'])+1)/n);H+=p['history'];spans.append((p['name'],start,start+T));start+=T
fig,ax=plt.subplots(4,1,figsize=(12,9),sharex=True,layout='constrained')
ax[0].plot(t,[h['table_next_dx_m']*1000 for h in H],label='Driven stage x');ax[0].plot(t,[(h['actual_corner_point_m'][0]-.855)*1000 for h in H],'--',label='Actual palm point x');ax[0].set_ylabel('Position (mm)');ax[0].legend()
ax[1].plot(t,[h['table_next_velocity_m_s']*1000 for h in H],color='tab:purple');ax[1].set_ylabel('Stage speed (mm/s)')
ax[2].plot(t,[h['actual_gap_min_m']*1000 for h in H],color='tab:green');ax[2].axhline(15,color='0.5',ls=':');ax[2].set_ylabel('Palm gap (mm)')
ax[3].plot(t,[h['forces'][2][1] for h in H],label='Palm normal');ax[3].axhline(12,color='r',ls=':',label='Retained 12 N cap');ax[3].set_ylabel('Palm normal (N)');ax[3].set_xlabel('Physical time after R24 loaded midpoint (s)');ax[3].legend()
for a in ax:
 for name,lo,hi in spans:
  if name in ('stop','lowerRecontact','reload4'):a.axvspan(lo,hi,alpha=.1,color='orange')
  a.axvline(lo,color='.8',lw=.5)
 a.grid(alpha=.2)
fig.suptitle(f'R25 reduced articulated body: stopping, release, recontact and recovery ({n})');fig.savefig(D/'r25-stop-recontact.png',dpi=130)
E=D/f'ENERGY-move-{n}.json'
if E.exists():
 e=json.load(open(E));TT=[];h=[];start=0.
 for p,ph in zip(e['phases'],r['phases']):
  T=ph['duration_s'];TT.extend(start+T*np.arange(1,len(p['rows'])+1)/n);h+=p['rows'];start+=T
 fig,ax=plt.subplots(3,1,figsize=(12,7),sharex=True,layout='constrained')
 ax[0].plot(TT,[x['stage_drive_N'] for x in h]);ax[0].set_ylabel('Drive x (N)')
 ax[1].plot(TT,[x['body_work_residual_J'] for x in h]);ax[1].set_ylabel('Body work residual (J)')
 ax[2].plot(TT,[x['stage_instant_work_residual_J'] for x in h]);ax[2].set_ylabel('Stage quadrature error (J)');ax[2].set_xlabel('Physical time (s)')
 for a in ax:a.grid(alpha=.2)
 fig.suptitle('R25 independent mechanical work ledger');fig.savefig(D/'r25-energy.png',dpi=130)
 fig,ax=plt.subplots(figsize=(8,4),layout='constrained');rows=e['impacts'];x=np.arange(len(rows));fields=['delta_kinetic_J','correction_work_J','foot_impulse_work_J','palm_impulse_work_J','relative_palm_impulse_work_J']
 for i,f in enumerate(fields):ax.bar(x+(i-2)*.15,[a[f]*1e6 for a in rows],.14,label=f.replace('_J','').replace('_',' '))
 ax.set_xticks(x,[a['phase'] for a in rows]);ax.set_ylabel('Work (µJ)');ax.legend(fontsize=8);ax.grid(axis='y',alpha=.2);ax.set_title('Frozen-configuration activation impulse work accounting');fig.savefig(D/'r25-activation-impulse.png',dpi=130)
