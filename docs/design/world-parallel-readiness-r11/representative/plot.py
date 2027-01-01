import pathlib,json,matplotlib.pyplot as plt,numpy as np
D=pathlib.Path(__file__).resolve().parent;H=json.load(open(D/'R11-RIGID.json'));fig,ax=plt.subplots(1,2,figsize=(11,4.5));
for r in H['results']:
 p=r['phases'][0];n=r['steps'];v=np.asarray(p['normal_force_history_N']);t=(np.arange(v.shape[1])+1)*.3/n;label=f"{n} / shift={r['redistribute']}";ax[0].plot(t,v[0],label=label);ax[1].plot(t,v[1],label=label)
for a,title in zip(ax,['new foot normal reaction','old foot normal reaction']):a.set(xlabel='extension accepted time (s)',ylabel='force (N)',title=title);a.legend();a.grid(alpha=.2)
fig.suptitle('R11 rigid unilateral: actual load redistribution before contact wrench failure');fig.tight_layout();fig.savefig(D/'r11-load-redistribution.png',dpi=140)
