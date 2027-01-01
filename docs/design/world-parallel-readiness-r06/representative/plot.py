import json,pathlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
d=pathlib.Path(__file__).resolve().parent; r=json.loads((d/'R06-CANDIDATES.json').read_text())
fig,axs=plt.subplots(1,3,figsize=(13,4))
for a in r['adult'][:2]:
 axs[0].plot([t['T_s'] for t in a['trials']],[1e3*t['fine']['min_COP_margin_m'] for t in a['trials']],'-o',label=a['profile'])
axs[0].axhline(0,color='black',lw=.9);axs[0].set(xlabel='Duration (s)',ylabel='Minimum CoP margin (mm)',title='Adult: fixed path, contact proxy');axs[0].legend()
c=r['child'][0]
for route in ['arc','three_phase']:
 ss=[t for t in c['trials'] if t['route']==route]
 axs[1].plot([t['lift_m']*100 for t in ss],[t['passed_samples'] for t in ss],'-o',label=route)
axs[1].set(xlabel='Lift (cm)',ylabel='Passing samples /162',title='Child: geometry + static support');axs[1].legend()
for sep in [.01,.02,.04]:
 ss=[u for u in r['utensil'] if u['mass_kg']==.04 and u['mu']==.3 and u['contact_separation_m']==sep]
 axs[2].plot([u['center_of_mass_offset_m']*100 for u in ss],[u['required_normal_each_N'] for u in ss],'-o',label=f'{sep*100:g} cm spacing')
axs[2].set(xlabel='COM offset (cm)',ylabel='Required normal (N), each',title='Utensil: ideal friction equilibrium');axs[2].legend()
fig.suptitle('R06 representative — proxies only, no actual body or engine test');fig.tight_layout();fig.savefig(d/'r06-body-physics.png',dpi=140)
