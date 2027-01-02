import json,numpy as np,pathlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=pathlib.Path(__file__).parent
def read(s):return json.load(open(D/s))
avail=[n for n in (120,240,480) if (D/f'R24-move-{n}.json').exists()]
n=max(avail);r=read(f'R24-move-{n}.json')
t=[];table=[];hand=[];force=[];feet=[];fx=[]
for j,p in enumerate(r['phases']):
 for h in p['history']:
  t.append(j*2.4+(h['k']+1)*2.4/n);table.append(h['table_next_dx_m']*1000);hand.append((h['actual_corner_point_m'][0]-.855)*1000);force.append(h['forces'][2][1]);feet.append(h['forces'][0][1]+h['forces'][1][1]);fx.append(h['forces'][2][0])
fig,ax=plt.subplots(3,1,figsize=(12,7),sharex=True,layout='constrained')
ax[0].plot(t,table,lw=3,label='Prescribed support displacement');ax[0].plot(t,hand,ls='--',label='Actual palm material point');ax[0].set_ylabel('x from target (mm)');ax[0].legend()
ax[1].plot(t,force,label='Palm normal');ax[1].axhline(12,c='r',ls=':',label='12 N retained cap');ax[1].set_ylabel('Palm normal (N)');ax[1].legend()
ax[2].plot(t,feet,label='Both feet normal');ax[2].set_ylabel('Feet normal (N)');ax[2].set_xlabel('Physical time (s)');ax[2].legend()
for a in ax:
 for j,p in enumerate(r['phases']):
  if j in (5,6,7):a.axvspan(j*2.4,(j+1)*2.4,alpha=.08,color='orange')
  a.axvline(j*2.4,color='0.8',lw=.5)
 a.grid(alpha=.2)
fig.suptitle(f'R24 reduced articulated proxy — guided 25 mm stage, {n} steps/phase')
fig.savefig(D/'r24-stage-motion.png',dpi=130)
e=read(f'ENERGY-move-{n}.json') if (D/f'ENERGY-move-{n}.json').exists() else None
if e:
 tt=[];act=[];work=[];left=[];right=[]
 for j,p in enumerate(e['phases']):
  for h in p['rows']:
   tt.append((j+(h['k']+1)/n)*2.4);act.append(h['actuator_N']);work.append(h['body_work_error_J']);F=h['ground_force_N'];left.append(sum(x[1] for x in F[:2]) if F else np.nan);right.append(sum(x[1] for x in F[2:]) if F else np.nan)
 fig,ax=plt.subplots(3,1,figsize=(12,7),sharex=True,layout='constrained')
 ax[0].plot(tt,act);ax[0].set_ylabel('Stage drive x (N)');ax[1].plot(tt,np.array(left)+right);ax[1].set_ylabel('Stage ground normal (N)');ax[2].plot(tt,work);ax[2].set_ylabel('Body work residual (J)');ax[2].set_xlabel('Physical time (s)')
 for a in ax:a.grid(alpha=.2)
 fig.suptitle('R24 prescribed 20 kg stage — independent force and work accounting')
 fig.savefig(D/'r24-stage-energy.png',dpi=130)
if (D/f'LOAD-move-{n}.json').exists():
 L=read(f'LOAD-move-{n}.json');fig,ax=plt.subplots(1,2,figsize=(10,5),layout='constrained');H=L['holds'];names=['Before move','After 25 mm']
 for a,component in zip(ax,('arm_wrist_force_N','arm_shoulder_moment_Nm')):
  v=np.array([h[component] for h in H]);xx=np.arange(3);a.bar(xx-.17,v[0],.34,label=names[0]);a.bar(xx+.17,v[1],.34,label=names[1]);a.set_xticks(xx,['x','y','z']);a.set_ylabel('N' if component.endswith('_N') else 'N m');a.set_title('Wrist force' if 'wrist' in component else 'Shoulder moment');a.grid(axis='y',alpha=.2);a.legend()
 fig.suptitle('Actual proxy joint wrench changes, not muscle capacity')
 fig.savefig(D/'r24-joint-wrench.png',dpi=130)
