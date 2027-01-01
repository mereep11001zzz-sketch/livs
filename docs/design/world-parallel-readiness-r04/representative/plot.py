import json,matplotlib.pyplot as plt,numpy as np
from pathlib import Path
D=Path(__file__).parent;Q=json.loads((D/'continuous-results.json').read_text())['rows'];U=json.loads((D/'manipulation-results.json').read_text())['rows'];C=json.loads((D/'child-step-results.json').read_text())['rows'][0]
fig,ax=plt.subplots(2,2,figsize=(11,7.2))
for a,r in zip(ax[0],Q[:2]):
 for x in r['results']:
  a.plot([p['fraction'] for p in x['samples']],[p['lower_m']*1000 for p in x['samples']],label=x['kind'])
 a.axhline(-1,color='r',linestyle=':',label='strict limit -1 mm');a.set(xlabel='rise path fraction (not seconds)',ylabel='continuous axial clearance (mm)',ylim=(-3.1,12),title=r['profile']+' / same fixture');a.legend()
a=ax[1,0];z=C['single_support_z_interval_m'];a.axvspan(z[0]*1000,z[1]*1000,color='lightgreen',label='right foot support');a.axvspan(-z[1]*1000,-z[0]*1000,color='lightblue',label='left foot support');a.axvline(0,color='red',label='symmetric COM');a.annotate('32.5 mm minimum shift',xy=(z[0]*1000,.4),xytext=(0,.75),arrowprops={'arrowstyle':'->'});a.set(xlabel='lateral coordinate (mm)',yticks=[],ylim=(0,1),title='Child: required asymmetric support (not solved)');a.legend(loc='lower center',fontsize=8)
a=ax[1,1];r=next(r for r in U if r['profile']=='P1800');v=np.array([s['handle_m'] for s in r['samples']]);a.plot(v[:,0],v[:,1],'-o',markersize=2);a.axhline(.7,color='gray',linestyle=':');a.scatter(v[0,0],v[0,1],color='green',label='start');a.scatter(v[-1,0],v[-1,1],color='blue',label='stage');a.set(xlabel='fore-aft local coordinate (m)',ylabel='height (m)',title='Utensil proxy 61 positions; grasp not solved');a.legend()
fig.suptitle('LIVS R04 geometry and movement candidates — no dynamics or measured LIVS body')
fig.tight_layout();fig.savefig(D/'r04-body-candidates.png',dpi=130)
