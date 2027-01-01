import json,csv,pathlib
import numpy as np
import matplotlib.pyplot as plt
P=pathlib.Path(__file__).parent
def t(n):return list(csv.DictReader((P/n).open(),delimiter='\t'))
rows=t('column-monthly.tsv');cap=t('N03-capacity-sensitivity.tsv')
fig,ax=plt.subplots(1,3,figsize=(14,4.3))
for hub in ['N06-U01','N06-U03']:
 for scenario,ls in [('base','-'),('plus40','--')]:
  r=[x for x in rows if x['group']==hub and x['scenario']==scenario and x['year']=='3'];ax[0].plot(range(1,13),[float(x['snow_mm']) for x in r],ls,label=hub+' '+scenario)
ax[0].set(title='Northern snow storage, year 3',xlabel='world month',ylabel='mm water equivalent');ax[0].legend(fontsize=8)
for h in ['N06-SOUTH-30','N06-SOUTH-60']:
 r=[x for x in rows if x['group']==h and x['scenario']=='base' and x['year']=='3'];ax[1].plot(range(1,13),[float(x['diagnostic_runoff_m3'])/1e6 for x in r],'-o',label=h)
ax[1].set(title='Southern alternative runoff',xlabel='world month',ylabel='million m³/month');ax[1].legend(fontsize=8)
cases=['base','halfday','quarterday','zero_initial','plus20','plus40'];x=np.arange(len(cases))
for i,k in enumerate([.75,1.]):
 val=[float(next(r['min_cyclic_capacity_m3'] for r in cap if r['scenario']==s and float(r['assumed_capture'])==k))/1e9 for s in cases];ax[2].bar(x+(i-.5)*.35,val,width=.35,label=f'{k*100:.0f}% diagnostic capture')
ax[2].axhline(1.825589943,color='k',linestyle='--',label='R04 expanded capacity');ax[2].set(xticks=x,xticklabels=cases,ylabel='billion m³',title='N03 cyclic storage sensitivity');ax[2].tick_params(axis='x',rotation=35,labelsize=8);ax[2].legend(fontsize=8)
fig.suptitle('LIVS R05-B | Prescribed forcing diagnostic only — actual water admission zero');fig.tight_layout();fig.savefig(P/'r05-water.png',dpi=130)
