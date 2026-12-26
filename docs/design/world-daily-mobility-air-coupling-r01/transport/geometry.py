#!/usr/bin/env python3
"""Independent all-mode reachability upper bounds and visited edge audit."""
import json
from pathlib import Path
from collections import deque
from run import build,load,N,D,M
from sim import MODES,routes,shortest
P=Path('w123-transport')
ns={p['hub_id']:p for p in load(N)['pilots']};ds={p['hub_id']:p for p in load(D)['pilots']}
out=[]
for hid,n in ns.items():
 for terra in ['K5','Hstrict']:
    c=build(n,ds[hid],terra,{});edges=c['edges'];fac={x['id']:x['node'] for x in c['facilities']}
    rows={}
    for mode in MODES:
       graph=routes({x['id']:x for x in c['nodes']},edges,mode,1,5)
       found=0;length=0;miss=[];alt=None
       for epi in c['episodes']:
           a,b=epi['origin_zone'],fac[epi['role']]
           q=deque([a]);seen={a}
           while q:
               u=q.popleft()
               for v,t,e in graph[u]:
                   if v not in seen:seen.add(v);q.append(v)
           if b in seen:found+=epi['persons']
           else:miss.append(dict(origin=a,destination=b,count=epi['persons'],cohort_id=epi['cohort_id']))
       if n['alternate_service']:
           pp,t=shortest(graph,'HISTORIC','ALT');ed={e['id']:e for e in edges}
           alt={'path_exists':pp is not None,'length_km':sum(ed[e]['length_km'] for e,_ in pp) if pp else None,'free_min':t/12 if t is not None else None}
       rows[mode]={'paired_person_leg_upper_bound':2*found,'outbound_tour_upper_bound':found,'no_path_episodes':miss,'ALT':alt}
    out.append(dict(hub_id=hid,terrain=terra,requested_tours=sum(e['persons'] for e in c['episodes']),mode=rows))
(P/'geometry-bounds.json').write_text(json.dumps(out,indent=2)+'\n')
for terra in ['K5','Hstrict']:
 print(terra,{m:sum(x['mode'][m]['paired_person_leg_upper_bound'] for x in out if x['terrain']==terra) for m in MODES})
