import numpy as np,json
from sweep_budget import continuous_events
rows=[]
for n in [1.,10.,100.]:
 for hazard in [.001,.1,1.,10.,100.,10000.]:
  for heat in [0.,.1,10.,10000.]:
   L=np.array([n, 2*n]);I=np.array([1.,.5]);K=np.array([[hazard/2,hazard],[hazard/4,hazard/2]]);m=np.array([.001,.002])
   e,raw,avail,hd,hu=continuous_events(L,I,K,m,heat)
   target=L*(-np.expm1(-(K@I)));use=target@m;frac=min(1.,heat/use) if use else 1.;expected=target*frac
   eerr=float(np.max(abs(e.sum(1)-expected))/max(n,1.));herr=abs(hu-expected@m);rerr=abs(e.sum(0).sum()-e.sum(1).sum())
   rows.append(dict(n=n,hazard=hazard,heat=heat,events=e.tolist(),droplet_error=eerr,heat_error=herr,event_error=rerr,ice_before=I.tolist(),ice_after=I.tolist(),positive=bool(np.all(L-e.sum(1)>=-1e-12)),heat_used=hu,raw_events=raw))
assert all(r['positive'] and r['droplet_error']<1e-12 and r['heat_error']<1e-12 and r['event_error']<1e-10 and r['heat_used']<=r['heat']+1e-12 for r in rows)
json.dump(rows,open('sweep-control-results.json','w'),indent=2);print('PASS',len(rows))
