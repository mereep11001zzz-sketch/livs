import json,pathlib,matplotlib.pyplot as plt,numpy as np
D=pathlib.Path(__file__).resolve().parent;R=json.load(open(D/'R12-WRENCH-DIAGNOSIS.json'));C=json.load(open(D/'R12-CONTROLLER.json'));fig,ax=plt.subplots(1,3,figsize=(13.5,4.2));
for r in R['baseline']:
 d=r['diagnosis'];lab=f"{r['steps']}, shift={r['redistribute']}";off=.14*(r['steps']==240)+.28*r['redistribute'];ax[0].bar(np.arange(3)+off,np.abs(d['residual_vector_Nm']),width=.12,label=lab)
ax[0].set_xticks(np.arange(3)+.21,['roll','yaw','pitch']);ax[0].set(ylabel='wrench residual (Nm)');ax[0].legend(fontsize=7)
for r in C['results']:
 if r['requested_preload_N']!=15:continue
 dt=r['phase_T_s']/r['steps'];seq=np.concatenate([np.array(p['normal_force_history_N']) for p in r['phases']],axis=1);t=(np.arange(seq.shape[1])+1)*dt;ax[1].plot(t,seq[0],label=f'{r["steps"]} steps');ax[2].plot(t,seq[1],label=f'{r["steps"]} steps')
for a,title in zip(ax[1:],['new foot normal','old foot normal']):a.set(xlabel='extension accepted time (s)',ylabel='normal force (N)',title=title);a.legend();a.grid(alpha=.2)
fig.suptitle('R12 support wrench diagnosis and contact/hold force control');fig.tight_layout();fig.savefig(D/'r12-wrench-and-hold.png',dpi=140)
