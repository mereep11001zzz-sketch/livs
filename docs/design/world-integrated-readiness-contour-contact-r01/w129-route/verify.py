from pathlib import Path
import sys,json,collections,hashlib
P=Path(__file__).resolve().parent.parent;OUT=P/'w129-route'
sys.path.insert(0,str(P/'w127-daily'))
from replay import old,station_access,staff_update,BASE
from profiles import profile_routes
from pairsafe import shortest,split_count
h='N21-U05'
a=json.load(open(P/'w128-route/route-network.json'));b=json.load(open(OUT/'route-network.json'))
for u,v in zip(a['pilots'],b['pilots']):
 assert u['hub_id']==v['hub_id'] and u['terrain']==v['terrain']
 assert u['new_nodes']==v['new_nodes'] and u['terminal_nodes']==v['terminal_nodes'] and u['added_edges']==v['added_edges'][:len(u['added_edges'])]
c=old.build_city(h);old.edge_updates(c,h,station_access(OUT/'route-network.json'));old.facility_updates(c,h,json.load(open(P/'w125-daily/facilities-adapted.json'))['facilities'])
staff=next(v for v in json.load(open(P/'w127-staff/exact-only/staff-duty-plan.json'))['variants'] if v['scenario']=='exact_duration_matched_75pct');staff=next(v for v in staff['hubs'] if v['hub_id']==h);sc=BASE.copy();staff_update(c,h,staff,sc)
g=profile_routes({n['id']:n for n in c['nodes']},c['edges'],'stepfree',sc)
rows=next(x['after'] for x in a['w128']['results'] if x['hub_id']==h)
for x in rows:x['recovered']=shortest(g,x['origin'],x['dest'])[0] is not None
assert sum(x['persons'] for x in rows)==37
out={'before':37,'recovered':sum(x['persons'] for x in rows if x['recovered']),'after':sum(x['persons'] for x in rows if not x['recovered']),'rows':rows,'unchanged_prior_records':True}
(OUT/'verification.json').write_text(json.dumps(out,indent=2)+'\n');print(out['recovered'],out['after'])
