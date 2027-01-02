import json,pathlib,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=pathlib.Path(__file__).parent;S=json.load(open(D/'TRACK-SUMMARY.json'));R=S['rows'];ns=[x['n'] for x in R]
old=json.load(open(D.parents[1]/'parallel-r25/body/TRACK-SUMMARY.json'))
fig,ax=plt.subplots(2,2,figsize=(11,7),layout='constrained')
x=np.arange(len(ns));oldK=[r['energy']['impacts'][0]['delta_kinetic_J']*1e6 for r in old['rows']];newK=[r['deltaK_J']*1e6 for r in R];aug=[x['result']['selected']['deltaK_J']*1e6 for x in S['augmented18_instant_diagnostic']]
ax[0,0].bar(x-.24,oldK,.23,label='R25 controller + impulse');ax[0,0].bar(x,newK,.23,label='R26 15DoF projection');ax[0,0].bar(x+.24,aug,.23,label='18DoF instantaneous diagnostic');ax[0,0].axhline(0,c='k',lw=.7);ax[0,0].set_ylabel('Kinetic jump (µJ)');ax[0,0].set_xticks(x,ns);ax[0,0].legend(fontsize=8)
oldv=[r['energy']['impacts'][0]['constrained_normal_velocity_m_s']*1000 for r in old['rows']];ax[0,1].bar(x-.17,oldv,.34,label='R25');ax[0,1].bar(x+.17,[r['normal_post_m_s']*1000 for r in R],.34,label='R26');ax[0,1].axhline(0,c='k',lw=.7);ax[0,1].set_xticks(x,ns);ax[0,1].set_ylabel('Post normal velocity (mm/s)');ax[0,1].legend()
minmom=[min(y['minimum_angular_residual_Nms'] for y in z['rows'] if y.get('minimum_angular_residual_Nms') is not None)*1e6 for z in S['global_angular_physical15']];augmom=[z['result']['selected']['global_angular_residual']*1e6 for z in S['augmented18_instant_diagnostic']]
ax[1,0].bar(x-.17,minmom,.34,label='15DoF minimum residual');ax[1,0].bar(x+.17,augmom,.34,label='18DoF instant');ax[1,0].set_xticks(x,ns);ax[1,0].set_ylabel('Angular impulse residual (µN m s)');ax[1,0].legend(fontsize=8)
ax[1,1].plot(ns,[r['palm_impulse_Ns']*1000 for r in R],'o-',label='15DoF');ax[1,1].plot(ns,[z['result']['selected']['impulses_Ns'][-1]*1000 for z in S['augmented18_instant_diagnostic']],'x--',label='18DoF instant');ax[1,1].set_ylabel('Palm impulse (mN s)');ax[1,1].set_xlabel('Subdivisions');ax[1,1].legend()
for a in ax.ravel():a.grid(alpha=.2)
fig.suptitle('R26 separated event: normal dissipation vs physical angular-momentum limitation');fig.savefig(D/'r26-impact-comparison.png',dpi=130)
n=max(ns);r=json.load(open(D/f'R26-recover-{n}.json'));H=r['history'];dt=[];start=0.;prev=None
for h in H:
 if h['phase']!=prev:
  if prev is not None:start=dt[-1]
  t0=h['t'];prev=h['phase']
 dt.append(start+h['t']+h['h']-t0)
fig,ax=plt.subplots(3,1,figsize=(11,7),sharex=True,layout='constrained')
ax[0].plot(dt,[h['forces'][2][1] for h in H]);ax[0].axhline(12,c='r',ls=':');ax[0].set_ylabel('Palm normal (N)');ax[1].plot(dt,[h['forces'][0][1]+h['forces'][1][1] for h in H]);ax[1].set_ylabel('Foot normal (N)');ax[2].plot(dt,[h['actual_target_error_m']*1e6 for h in H]);ax[2].set_ylabel('Target error (µm)');ax[2].set_xlabel('Time after event (s)')
for a in ax:a.grid(alpha=.2)
fig.suptitle('15DoF reduced finite recovery only — physical impact gate failed');fig.savefig(D/'r26-reduced-recovery.png',dpi=130)
