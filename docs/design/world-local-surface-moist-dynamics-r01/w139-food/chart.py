from pathlib import Path
import csv,matplotlib,numpy as np
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
r=list(csv.DictReader((P/'annual.csv').open()));b=list(csv.DictReader((P/'robust-household-bound.csv').open()))
sc=['PLAN_BASE','PLAN_DRY50','PLAN_DRY25','PLAN_ZERO_CAPTURE','INVALID_W138_LEGACY','INVALID_W138_SAT','INVALID_W138_REFINED']
x=np.arange(len(sc));water=[sum(float(z['external_water_m3']) for z in r if z['scenario']==s)/1e6 for s in sc]
fig,ax=plt.subplots(2,2,figsize=(13,8),layout='constrained')
ax[0,0].bar(x,water,color=['#358a96']*4+['#a9a9a9']*3);ax[0,0].set_xticks(x,[s.replace('PLAN_','').replace('INVALID_W138_','X\n') for s in sc],fontsize=8);ax[0,0].set_ylabel('Million m³ over six years');ax[0,0].set_title('External gross water — invalid wet sources grey')
sc2=['PLAN_OUTAGE_OLD','PLAN_RESERVE14','PLAN_RESERVE16'];x2=np.arange(3)
gap=[sum(float(z['life_net_water_unmet_m3']) for z in r if z['scenario']==s)/1e3 for s in sc2]
har=[sum(float(z['cereal_harvest_t']) for z in r if z['scenario']==s)/1e3 for s in sc2]
ax[0,1].bar(x2-.18,gap,.36,label='Water shortage · 1000m³',color='#447ba4');t=ax[0,1].twinx();t.bar(x2+.18,har,.36,label='Cereal harvested · 1000t',color='#c39242');ax[0,1].set_xticks(x2,['Old priority','Reserve 14d','Reserve 16d']);ax[0,1].set_title('Household reservation vs crop yield');ax[0,1].legend(loc='upper left',fontsize=8);t.legend(loc='upper right',fontsize=8)
x3=np.arange(len(b));y=[float(z['required_shared_donor_peak_m3_day'])/1000 if z['all_planning_conditions_feasible']=='True' else 0 for z in b]
ax[1,0].bar(x3,y,color=['#b0b0b0' if v==0 else '#358a96' for v in y]);ax[1,0].set_xticks(x3,[z['reserve_days']+'d' for z in b]);ax[1,0].set_title('Household-only robust lower bound · 14d outage');ax[1,0].set_ylabel('Shared donor peak · 1000m³/day')
for i,v in enumerate(y):ax[1,0].text(i,v+4,'Infeasible' if not v else f'{v:.1f}',ha='center',fontsize=9)
q=list(csv.DictReader((P/'climate-quality-gate.csv').open()))[:4];x4=np.arange(4);v=[int(z['heldout30_pass']) for z in q];ax[1,1].bar(x4,v,color=['#358a96']+['#a9a9a9']*3);ax[1,1].axhline(30,color='darkred',ls='--',label='Required 30/30');ax[1,1].set_xticks(x4,['W137 provisional','Legacy joint','Sat joint','Sat refined'],rotation=12,fontsize=8);ax[1,1].set_ylim(0,33);ax[1,1].set_title('Held-out climate quality (no source adopted)');ax[1,1].legend(fontsize=8)
fig.suptitle('WORLD139 • robust planning envelopes, not actual infrastructure or rights',fontsize=14)
fig.savefig(P/'WORLD139-robust-supply.png',dpi=150)
