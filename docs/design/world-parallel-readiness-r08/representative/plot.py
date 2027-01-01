import json,pathlib,numpy as np,matplotlib.pyplot as plt
D=pathlib.Path(__file__).resolve().parent;R=json.loads((D/'R08-CANDIDATES.json').read_text());fig,ax=plt.subplots(1,3,figsize=(13,4));s=R['results'][0];
for tr in s['trials']:
 t=tr['timed'];d=[x['total_s'] for x in t];lab=f'lift {int(tr["lift_m"]*100)}cm';ax[0].plot(d,[sum(p['fine']['failed_contact_samples'] for p in x['phases']) for x in t],marker='o',label=lab);ax[1].plot(d,[min(p['fine']['min_COP_bbox_margin_m'] for p in x['phases'])*1000 for x in t],marker='o',label=lab);ax[2].plot(d,[max(p['fine']['max_joint_wrench_Nm'] for p in x['phases']) for x in t],marker='o',label=lab)
for a,y in zip(ax,['infeasible samples','min CoP bbox margin (mm)','max solved joint moment (Nm)']):a.set(xlabel='total candidate duration (s)',ylabel=y);a.legend();a.grid(alpha=.2)
ax[1].axhline(0,color='gray');fig.suptitle('R08: seven rigid-segment inverse dynamics — imposed trajectory, not actual body execution');fig.tight_layout();fig.savefig(D/'r08-articulated-dynamics.png',dpi=140)
