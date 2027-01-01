import evaluate as E,json,numpy as np,itertools
from pathlib import Path
D=Path(__file__).parent; X=E.X; R=json.loads((D/'results.json').read_text()); tests=[]
for v in X['variants']:
 states=[]
 for s in v['seats']:
  p=X['profiles'][s['hypothetical_profile_id']]; r=next(r['dining'] for r in R['assigned_trajectories'] if r['seat']==s['seat_id']); pa=r['inferred_dimensions_m']; st=E.state(np.array(r['joints']['H']),np.array(r['joints']['A']),0,p,pa); o,b,_=E.frame(v,s,0); segs=[(name,points@b+o,rr) for name,points,rr in st['segments']]; states.append((s['seat_id'],segs))
 for (id1,ss1),(id2,ss2) in itertools.combinations(states,2):
  best=(1e9,None,None)
  for n,a,r in ss1:
   for m,c,q in ss2:
    delta=np.linalg.norm(a[:,None,:]-c[None,:,:],axis=2)-r[:,None]-q[None,:]; d=float(delta.min());
    if d<best[0]:best=(d,n,m)
  tests.append({'variant':v['variant_id'],'seats':[id1,id2],'minimum_sampled_capsule_clearance_m':best[0],'parts':list(best[1:]),'status':'PROXY_NO_OVERLAP' if best[0]>=-E.EPS else 'PROXY_OVERLAP_FAIL','limits':'sampled trunk and legs only, not eyes/head/arms/hands/feet or actions'})
(D/'simultaneous-results.json').write_text(json.dumps({'scope':'Same static three assigned seated states; no actions or concurrent routes', 'pairs':tests},indent=2)+'\n'); print(tests)
