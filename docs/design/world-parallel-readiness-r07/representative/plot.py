import pathlib,json,numpy as np,matplotlib.pyplot as plt
D=pathlib.Path(__file__).resolve().parent;R=json.loads((D/'R07-CANDIDATES.json').read_text());fig,ax=plt.subplots(1,3,figsize=(14,4.6));r=R['child'][0]
for t in r['trials']:
 vals=[min(p['timed'][i]['fine']['min_COP_margin_m'] for p in t['phases'])*1000 for i in range(3)];ax[0].plot([1.5,3,6],vals,marker='o',label=f"lift {int(t['lift_m']*100)} cm")
ax[0].axhline(0,color='gray');ax[0].set(xlabel='candidate total duration (s)',ylabel='minimum COP margin (mm)',title='Child route: point-mass sample');ax[0].legend()
for r in [R['adult'][0],R['adult'][1]]:
 x=[t for t in r['cases'] if t['T_s']==4];ax[1].plot([t['uncertainty_m']*1000 for t in x],[t['clearance_budget_remaining_m']*1000 for t in x],marker='o',label=r['profile'])
ax[1].axhline(0,color='gray');ax[1].set(xlabel='uncertainty budget (mm)',ylabel='prior lower bound minus budget (mm)',title='Adult: clearance not robust');ax[1].legend()
for err in [0,.002]:
 rows=[x for x in R['utensil'] if x['geometry_uncertainty_m']==err];ax[2].scatter([x['mass_kg']*1000 for x in rows],[x['required_normal_each_N'] for x in rows],alpha=.25,label=f'offset +/ separation - {int(err*1000)} mm')
ax[2].set(xlabel='utensil mass (g)',ylabel='ideal normal load/contact (N)',title='Utensil: static model with inertial load');ax[2].legend(fontsize=7);fig.suptitle('R07 screening only — no actual body, grasp, or measured action time');fig.tight_layout();fig.savefig(D/'r07-body-physics.png',dpi=130)
