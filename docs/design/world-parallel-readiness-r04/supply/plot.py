import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import csv, pathlib
D=pathlib.Path(__file__).resolve().parent
def t(n):return list(csv.DictReader((D/n).open(),delimiter='\t'))
fig,ax=plt.subplots(1,3,figsize=(13,4))
for k in ['N06-U01','N06-U03']:
 r=[a for a in t('north-source-monthly.tsv') if a['hub_id']==k]
 ax[0].plot(range(1,13),[float(a['max_monthmean_land_C']) for a in r],'.-',label=k)
ax[0].axhline(0,color='k',ls='--');ax[0].legend();ax[0].set(title='Northern diagnostic: warmest cell',xlabel='World month',ylabel='Land monthly mean (°C)')
for k in ['30km','60km']:
 r=[a for a in t('south-monthly-alternatives.tsv') if a['alternative']==k]
 ax[1].plot(range(1,13),[float(a['incremental_local_diagnostic_m3'])/1e6 for a in r],'.-',label=k)
ax[1].set(title='South alternative, restore seasonality',xlabel='World month',ylabel='Unique local runoff (million m³)');ax[1].legend()
for k,name in [('prior_capture_model','Prior capture'),('local_unique_physical_diagnostic','Local runoff diagnostic')]:
 for cap in ['strict','expanded']:
  r=[a for a in t('periodic-country-feasibility.tsv') if a['country_id']=='N03' and a['source']==k and a['storage']==cap]
  ax[2].plot([float(a['capture_fraction'])*100 for a in r],[(float(a['domestic_gap_m3'])+float(a['farm_gap_m3']))/1e9 for a in r],'.-',label=name+' / '+cap)
ax[2].set(title='N03 annual cyclic deficit',xlabel='Assumed capture %',ylabel='Gap (billion m³)');ax[2].legend(fontsize=7)
fig.suptitle('LIVS R04-B — diagnostic only, actual water admission zero');fig.tight_layout();fig.savefig(D/'r04-water.png',dpi=115)
