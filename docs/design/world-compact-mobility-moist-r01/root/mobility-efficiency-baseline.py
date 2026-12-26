from pathlib import Path
import gzip,json,hashlib
from collections import defaultdict
P=Path(__file__).resolve().parent.parent
def read(p):
 x=P/p
 if x.suffix=='.gz':return json.load(gzip.open(x,'rt'))
 return json.loads(x.read_text())
src='w124-daily/comparison.json.gz';access='w124-access/network-candidate.json.gz';net='w123-terrain/pilot-network.json'
old=read(net);extra=read(access);lengths={}
for p in old['pilots']:
 lengths[p['hub_id']]={e['id']:e['length_m'] for e in p['edges']}
for p in extra['pilots']:
 if p['terrain']=='Hstrict':lengths[p['hub_id']].update({e['id']:e['length_m'] for e in p['added_edges']})
def summarize(data,lengths):
 cases=defaultdict(list)
 for r in data:
  t=r['totals'];hub=r['hub_id'];person_m=0
  for e in r['edge_load']:
   assert e['edge'] in lengths[hub];person_m+=lengths[hub][e['edge']]*e['person_trips']
  cases[r['scenario']].append(dict(hub_id=hub,requested=t['requested_tours'],admitted=t['out_admitted'],home_returned=t['home_returned'],unreachable=t['out_no_path'],facility_queue=t['out_facility_queue'],travel_person_ticks=t['out_travel_person_ticks']+t['return_travel_person_ticks'],facility_wait_person_ticks=t['facility_wait_person_ticks']+t['return_gate_wait_person_ticks'],person_m=person_m,peak_edge_queue=r['peak_edge_queue'],peak_facility_queue=r['peak_facility_queue']))
 return {k:{'total':{x:sum(r[x] for r in v) for x in ['requested','admitted','home_returned','unreachable','facility_queue','travel_person_ticks','facility_wait_person_ticks','person_m']},'rows':v} for k,v in cases.items()}
a=summarize(read(src)['results'],lengths)
for k,v in a.items():
 s=v['total'];assert s['requested']==7414
 # time is recorded for admitted departures and returned arrivals only; other activity states excluded.
 count=s['admitted']+s['home_returned'];s['mean_recorded_travel_min_per_admitted_or_returned_leg']=s['travel_person_ticks']*5/60/count if count else None
 s['mean_recorded_facility_wait_min_per_admitted_or_returned_leg']=s['facility_wait_person_ticks']*5/60/count if count else None
 # person-m via actual dispatched edge loads, includes in-motion and failed end-of-day partial paths; denominator is request count, not completed trips.
 s['all_dispatched_edge_person_km_per_requested_tour']=s['person_m']/1000/s['requested']
out={'status':'Same W124 conditional trip ledger. 5 sec ticks. Travel mean recorded only for admitted or returned legs; dispatched edge person-km includes unresolved partial paths and cannot be treated as actual completed-tour distance. Network construction length separate. No measured transit service or structural claim.', 'source_sha256':{x:hashlib.sha256((P/x).read_bytes()).hexdigest() for x in [src,access,net]},'cases':a}
(P/'w125-root/mobility-efficiency-baseline.json').write_text(json.dumps(out,indent=2)+'\n')
for k in ['combined_10pct','combined_0pct','combined_20pct','all_geometry_10pct']:
 print(k,a[k]['total'])
