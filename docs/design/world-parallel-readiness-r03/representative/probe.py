import evaluate as E, numpy as np, math,json
from pathlib import Path
for v in E.X['variants'][:1]:
 for s in v['seats']:
  p=E.P[s['hypothetical_profile_id']];pa=E.params(p);pa['taper']=.65
  o,b,obs=E.frame(v,s,.35); r=pa['r'];sh=s['settings']['seat'];dep=s['settings']['depth']
  cand=[]
  for hx in np.linspace(r+.02,dep-r-.01,12):
   for ax in np.linspace(dep-.1,dep+.24,18):
    for tilt in [0,15,30,45,55]:
     st=E.state(np.array([hx,sh+r]),np.array([ax,pa['ankle']]),math.radians(tilt),p,pa)
     if st is None:continue
     h,c=E.collision(st,obs);su=E.support(st,obs,s['seat_id'],pa,True)
     if h or not su['stable'] or len(su['foot'])!=2 or 'seat' not in su['links']:continue
     if su['margin_m'] is None:continue
     sf=E.support(st,obs,s['seat_id'],pa,False)
     cand.append((hx,ax,tilt,sf['margin_m'],c))
  print(s['seat_id'],len(cand),'foot only',sum(x[3]>=-.003 for x in cand), sorted(cand,key=lambda a:a[3],reverse=True)[:6],flush=True)
