import json,pathlib,matplotlib.pyplot as plt,numpy as np
D=pathlib.Path(__file__).resolve().parent;R=json.loads((D/'R09-CANDIDATES.json').read_text());fig,ax=plt.subplots(1,3,figsize=(13,4))
for h in [.04,.08,.12]:
 for n in [12,24]:
  r=[x for x in R['results'] if x['lift_m']==h and x['steps_per_phase']==n];x=[v['total_candidate_s'] for v in r];lab=f'{int(h*100)}cm / {n} steps';ls='--' if n==12 else '-';ax[0].plot(x,[v['integrated_time_s'] for v in r],ls,marker='o',label=lab);ax[1].plot(x,[max(p['max_position_error_m'] for p in v['phases'])*1000 for v in r],ls,marker='o',label=lab);ax[2].plot(x,[max(p['max_forward_equation_residual'] for p in v['phases']) for v in r],ls,marker='o',label=lab)
ax[0].plot([1.5,6],[1.5,6],':k',label='full duration');ax[0].set(ylabel='integrated duration (s)');ax[1].set(ylabel='max tracking error (mm)');ax[2].set(ylabel='generalized equation residual',yscale='log');
for a in ax:a.set(xlabel='candidate duration (s)');a.grid(alpha=.2)
ax[0].legend(fontsize=7);fig.suptitle('R09 constrained forward numerical fixture — stop on infeasible support or geometry');fig.tight_layout();fig.savefig(D/'r09-forward-dynamics.png',dpi=140)
if (D/'R09-MASS-CONTROLLER.json').exists():
 fig,ax=plt.subplots(1,2,figsize=(11,4));colors={'R09-REFINEMENT.json':'#b16324','R09-MASS-CONTROLLER.json':'#28677c'}
 for n,c in colors.items():
  rows=json.loads((D/n).read_text());x=np.arange(len(rows));labs=[f'{r["total_candidate_s"]:g}s /{r["steps_per_phase"]}\n{r["lift_m"]*100:g}cm' for r in rows];label='original / refined' if n.startswith('R09-REF') else 'mass-scaled PD'
  off=0 if n.startswith('R09-REF') else len(json.loads((D/'R09-REFINEMENT.json').read_text()));x=x+off
  ax[0].bar(x,[r['integrated_time_s']/r['total_candidate_s'] for r in rows],color=c,label=label);ax[1].bar(x,[max(p['max_position_error_m'] for p in r['phases'])*1000 for r in rows],color=c);lab2=([t.get_text() for t in ax[0].get_xticklabels()] if off else [])+labs
  for a in ax:a.set_xticks(range(len(lab2)),lab2,fontsize=7)
 ax[0].set(ylabel='fraction integrated',ylim=(0,1.1));ax[0].axhline(1,c='k',lw=.8);ax[1].set(ylabel='maximum tracking error (mm)',yscale='log');ax[0].legend();fig.suptitle('R09 additional refinement and distinct controller — thresholds unchanged');fig.tight_layout();fig.savefig(D/'r09-controller-refinement.png',dpi=140)
