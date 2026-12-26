"""Independent replay of W126/W127 reservations. Measured standing-equivalent
occupation of reserved dock slots, not physical upstream wait or wheelchair units.
Run from scratch root, passing network.json and one or more replay.json.gz.
"""
import collections as C, gzip, json, sys, pathlib, hashlib
def read(f):
 return json.load(gzip.open(f,'rt') if str(f).endswith('.gz') else open(f))
def audit(network, filepath):
 caps={d['dock_node_id']:d['queue_capacity_persons'] for p in network['pilots'] if p['terrain']=='Hstrict' for t in p['terminal_nodes'] for d in t['docks']}
 raw=read(filepath); results=[]
 for r in raw['results']:
  ticks=1440*12
  events=C.defaultdict(list)
  for e in r['station_events']: events[e['dock']].append(e)
  board=C.Counter()
  for e in r['lift_events']: board[e['from_node']]+=e['boarded']
  rows=[]
  for k,ev in events.items():
   assert k in caps,(k,'missing capacity')
   peak=prev=t=person_ticks=full_ticks=nb=nr=0
   for e in ev:
    assert t<=e['tick']<=ticks
    dt=e['tick']-t;person_ticks+=prev*dt;full_ticks+=(prev==caps[k])*dt;t=e['tick']
    assert e['people']>0
    if e['kind']=='reserve':prev+=e['people'];nr+=e['people']
    elif e['kind']=='board':prev-=e['people'];nb+=e['people']
    else:raise ValueError(e)
    assert 0<=prev<=caps[k] and prev==e['reserved']
    peak=max(peak,prev)
   person_ticks+=prev*(ticks-t);full_ticks+=(prev==caps[k])*(ticks-t)
   assert nr-nb==prev and nb==board[k] and prev==r['dock_reserved_end'].get(k,0) and peak==r['dock_peak'].get(k,0)
   rows.append(dict(dock=k,cap=caps[k],peak=peak,boarded=nb,reserved_end=prev,reservation_person_minutes=person_ticks/12,full_minutes=full_ticks/12))
  assert all(k in events or n==0 for k,n in board.items())
  totals=r['totals'];assert totals['requested_tours']==sum(x['requested_tours'] for x in r['by_cohort'].values())
  sums={k:sum(v.get(k,0) for v in r['by_cohort'].values()) for k in ('home_returned','out_no_path','out_facility_queue','out_edge_queue','out_travel_end','return_no_path','return_edge_queue','return_travel_end','return_gate_queue','activity_end')}
  assert all(totals.get(k,0)==v for k,v in sums.items())
  assert totals['requested_tours']==sum(sums.values()),(r['hub_id'],totals['requested_tours'],sums)
  results.append(dict(hub_id=r['hub_id'],tours=totals['requested_tours'],returned=totals['home_returned'],by_dock=sorted(rows,key=lambda r:-r['reservation_person_minutes']),lift_wait_person_min=sum(v.get('wait_person_ticks',0) for v in r['lift_service'].values())/12,staff_arrived=r['staff_arrived'],staff_returned=r['staff_tours_returned']))
 return dict(file=str(filepath),source_sha256=hashlib.sha256(pathlib.Path(filepath).read_bytes()).hexdigest(),cases=results)
if __name__=='__main__':
 network=read(sys.argv[1])
 out=[audit(network,f) for f in sys.argv[2:]]
 print(json.dumps(out,indent=2))
