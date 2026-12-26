"""Independent staff travel decomposition: actual arrivals vs geometric travel lower bound."""
from pathlib import Path
import json,gzip,collections
P=Path(__file__).parent;B=P.parent
from replay import station_access
def read(p): return json.load(gzip.open(p,'rt'))
def evaluate(tag):
 x=read(P/(tag+'.json.gz'));sc=x['parameters'];s=next(k for k in x['source_sha256'] if 'staff-duty-plan' in k);v=next(v for v in json.load(open(B/s))['variants'] if v['geometry_case']=='station' and v['scenario']==sc['scenario'])
 staff={w['worker_id']:w for h in v['hubs'] for w in h['workers']}
 fs=next(k for k in x['source_sha256'] if 'facilities-adapted' in k)
 # actual facility nodes from fixed adapted table, use staff plan facility node.
 access=next(k for k in x['source_sha256'] if 'w128-route/' in k or 'w129-route/' in k)
 eds={r['hub_id']:{e['id']:e for e in r['edges']} for r in station_access(B/access)}
 rows=[]
 for h in x['results']:
  arr={e['worker_id']:e for e in h['staff_events'] if e['kind']=='arrive'}
  routes={(e['profile'],e['origin'],e['destination']):e for e in h['routes']}
  for wid,e in arr.items():
   w=staff[wid];r=routes[e['profile'],w['origin_zone'],w['facility_node']]
   route=r['edges'];expected=sum(n for _,n in route);motion=sum(eds[h['hub_id']].get(k,{}).get('lift_travel_ticks',n) for k,n in route)
   actual=e['tick']-w['depart_min']*12;slack=(w['shift_start_min']-w['depart_min'])*12
   assert actual>=motion
   rows.append({'id':wid,'hub':h['hub_id'],'facility':w['facility_id'],'profile':e['profile'],'delay_ticks':max(0,actual-slack),'travel_ticks':actual,'motion_lower_bound_ticks':motion,'waiting_or_processing_ticks':actual-motion,'available_travel_ticks':slack,'impossible_at_given_departure_without_waits':motion>slack,'lift_count':sum(eds[h['hub_id']].get(k,{}).get('access_class')=='lift' for k,n in route)})
 late=[r for r in rows if r['delay_ticks']>0]
 return {'case':tag,'arrived':len(rows),'late':len(late),'geometrically_late':sum(r['impossible_at_given_departure_without_waits'] for r in late),'late_delay_person_min':sum(r['delay_ticks'] for r in late)/12,'max_delay_min':max((r['delay_ticks'] for r in late),default=0)/12,'late_records':late}
if __name__=='__main__':
 tags=['baseline','route-normal','baseline-power','route-power','historic-double','announced-power']
 out=[evaluate(t) for t in tags if (P/(t+'.json.gz')).exists()]
 (P/'temporal-audit.json').write_text(json.dumps(out,indent=2)+'\n')
 print([{k:v for k,v in r.items() if k!='late_records'}for r in out])
