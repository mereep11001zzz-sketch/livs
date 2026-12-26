from pathlib import Path
import gzip,json,hashlib,collections
P=Path(__file__).resolve().parent.parent
def read(p):
 z=P/p
 return json.load(gzip.open(z,'rt')) if z.suffix=='.gz' else json.loads(z.read_text())
ns='w123-terrain/pilot-network.json';old='w124-access/network-candidate.json.gz';new='w125-access/compact-network.json.gz';pr='w125-access/conflict-pruned-network.json.gz'
lengths={r['hub_id']:{e['id']:e['length_m'] for e in r['edges']} for r in read(ns)['pilots']}
for f in [old,new,pr]:
 for p in read(f)['pilots']:
  if p['terrain']=='Hstrict':lengths[p['hub_id']].update({e['id']:e['length_m'] for e in p['added_edges']})
sources=['w125-daily/comparison.json.gz','w125-daily/extra.json.gz','w125-daily/operations.json.gz','w125-daily/pruned-operations.json.gz']
rows=collections.defaultdict(list)
for f in sources:
 for r in read(f)['results']:
  t=r['totals'];hub=r['hub_id'];meter=0
  for e in r['edge_load']:
   assert e['edge'] in lengths[hub],(hub,e['edge']);meter+=e['person_trips']*lengths[hub][e['edge']]
  rows[r['scenario']].append(dict(hub_id=hub,requested=t['requested_tours'],admitted=t['out_admitted'],home_returned=t['home_returned'],unreachable=t['out_no_path'],facility_queue=t['out_facility_queue'],travel_person_ticks=t['out_travel_person_ticks']+t['return_travel_person_ticks'],facility_wait_person_ticks=t['facility_wait_person_ticks']+t['return_gate_wait_person_ticks'],person_m=meter))
out={}
for k,v in rows.items():
 assert len(v)==6
 s={x:sum(r[x] for r in v) for x in ['requested','admitted','home_returned','unreachable','facility_queue','travel_person_ticks','facility_wait_person_ticks','person_m']};assert s['requested']==7414
 count=s['admitted']+s['home_returned'];s['mean_recorded_travel_min_per_admitted_or_returned_leg']=s['travel_person_ticks']*5/60/count if count else None
 s['mean_recorded_facility_wait_min_per_admitted_or_returned_leg']=s['facility_wait_person_ticks']*5/60/count if count else None
 s['all_dispatched_edge_person_km_per_requested_tour']=s['person_m']/1000/s['requested']
 out[k]={'total':s,'rows':v}
doc={'scope':'Comparison uses same W124 definitions; dispatched edge-person-km includes unresolved partial movement, count-weighted recorded travel only for admitted or returned legs; actual construction and operation unknown. Low totals can mean blocked travel. Source file matched cases separately.','source_sha256':{p:hashlib.sha256((P/p).read_bytes()).hexdigest() for p in [ns,old,new,pr]+sources},'cases':out}
(P/'w125-root/mobility-efficiency-comparison.json').write_text(json.dumps(doc,indent=2)+'\n')
for k in ['W124_combined_10pct','W125_combined_10pct','W125_conflict_pruned_10pct','W125_same_role_fallback_10pct','operation_candidate_75pct','pruned_operation_candidate_75pct']:
 z=out[k]['total'];print(k,z['home_returned'],round(z['mean_recorded_travel_min_per_admitted_or_returned_leg'],3),round(z['mean_recorded_facility_wait_min_per_admitted_or_returned_leg'],3),round(z['all_dispatched_edge_person_km_per_requested_tour'],3))
