import csv,json,numpy as np
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path('w140-hydro');r=list(csv.DictReader(open(P/'unit-power-budget.csv')));q=list(csv.DictReader(open(P/'fixed-temperature-boundary-requirement.csv')))
fig,axs=plt.subplots(2,1,figsize=(12,8),constrained_layout=True);i=np.arange(4)
for j,d in enumerate([14.,91.25]):
 x=[z for z in r if z['domain']=='global' and float(z['mapping_days_per_season'])==d]
 axs[0].bar(i+(j-.5)*.32,[float(z['old_E_power_W_m2']) for z in x],.30,label=f'Old E / {d:g} d'
 ,color=['#b54d3f','#45839d'][j])
x=[z for z in r if z['domain']=='global' and float(z['mapping_days_per_season'])==14]
axs[0].plot(i,[float(z['TOA_W_m2']) for z in x],'k--',label='Geometric incoming TOA')
axs[0].plot(i,[float(z['illustrative_surface_SW_W_m2']) for z in x],color='#4a9a58',label='Illustrative absorbed surface SW')
axs[0].set_xticks(i,['N spring','N summer','N autumn','N winter']);axs[0].set_ylabel('Global mean W/m²');axs[0].legend(ncol=2);axs[0].set_title('Same legacy annual evaporation depth, incompatible physical time interpretation')
ids=['ocean_equatorial','P143','P144','W138_worst_cell'];i=np.arange(len(ids))
for j,d in enumerate([14.,91.25]):
 vals=[np.mean([float(z['required_external_surface_heat_W_m2']) for z in q if float(z['days_per_season'])==d and z['sample']==n]) for n in ids]
 axs[1].bar(i+(j-.5)*.32,vals,.30,label=f'{d:g}d seasonal mapping',color=['#b54d3f','#45839d'][j])
axs[1].set_title('Old-temperature conditional external surface heat requirement (not observed)')
axs[1].set_xticks(i,ids);axs[1].set_ylabel('Mean required W/m²');axs[1].legend()
fig.suptitle('WORLD140 — forcing units and energy-bound diagnostics, not a climate model')
fig.savefig(P/'LIVS-WORLD140-boundary.png',dpi=150)
