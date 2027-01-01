import pathlib,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import evaluate as E
D=pathlib.Path(__file__).parent; M=json.loads((D/'motion-results.json').read_text());R=json.loads((D/'reach-near-results.json').read_text())
fig,ax=plt.subplots(2,3,figsize=(12,7.5))
for j,row in enumerate(M['rows'][:3]):
 p=ax[0,j];q=ax[1,j];r=row.get('shift25_footrest_counterfactual',row['unchanged_footrest']); seq=r['samples'];c='tab:blue' if j<2 else 'tab:orange'
 v=E.X['variants'][0]; seat=v['seats'][j]; _,_,obs=E.frame(v,seat,.35)
 for name,l,h in obs:
  if name not in [seat['seat_id']+'/seat','table/top','footrest']:continue
  if name=='footrest' and j==2:l=l-[.25,0,0];h=h-[.25,0,0]
  p.add_patch(Rectangle((l[0],l[1]),h[0]-l[0],h[1]-l[1],alpha=.45,color='gray'))
 for k in [0,40,80,120,160]:
  z=seq[k]['joints'];A,K,H,Q=[z[n] for n in 'AKHQ'];path=np.array([A,K,H,Q]);p.plot(path[:,0],path[:,1],'-o',color=c,alpha=.3+.7*k/160,ms=3)
 p.axhline(0,color='black',lw=.8);p.set_title(row['profile']+' | '+('footrest shift 0.25 m' if j==2 else 'fixture unchanged'));p.set_aspect('equal');p.set_xlim(0,1.1);p.set_ylim(-.03,1.7);p.set_xlabel('local x (m)');p.set_ylabel('y (m)')
 t=[s['fraction'] for s in seq];q.plot(t,[s['min_clearance_m']*1000 for s in seq],label='clearance (mm)',color=c);q.axhline(-3,color='green',ls='--',label='R02 -3 mm');q.axhline(-1,color='red',ls=':',label='strict -1 mm');q.set_xlabel('path fraction (not time)');q.set_ylabel('clearance (mm)');q.set_ylim(-4,5);q.legend(fontsize=7)
fig.suptitle('R03 sampled proxy paths: adult 4/6 unchanged; child 2/2 only changed fixture\nNo dynamics, grip, true body, operational duration or acceptance',fontsize=14)
fig.tight_layout();fig.savefig(D/'motion-candidates.png',dpi=130)
