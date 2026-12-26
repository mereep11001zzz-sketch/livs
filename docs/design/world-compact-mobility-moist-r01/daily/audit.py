#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,gzip,math,collections
P=Path(__file__).resolve().parent;BASE=P.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
for n in ['access-adapted','access-pruned-adapted','operation-adapted','operation-pruned-adapted']:
 q=read(P/(n+'.json'));assert sha(BASE/q['source'])==q['source_sha256']
q=read(P/'facilities-adapted.json')
if sha(BASE/q['source'])!=q['source_sha256']:
 eq=read(P/'facility-source-equivalence.json');assert eq['run_raw_source_sha256']==q['source_sha256'] and eq['final_metadata_source_sha256']==sha(BASE/q['source']) and eq['run_adapter_sha256']==sha(P/'facilities-adapted.json')
 projected=[]
 for r in read(BASE/q['source'])['facilities']:
  l=r['layout'];il=None
  if l.get('floors',1)>1 and r['pass']:il=dict(cabin_capacity=int(l['lift_passengers_per_cycle_candidate']),cycle_ticks=math.ceil(l['lift_cycle_s_candidate']/5),ground_floor_slots=l['floor_plans'][0]['desk_slots'],floor_desk_slots=[x['desk_slots'] for x in l['floor_plans']])
  projected.append(dict(hub_id=r['hub_id'],facility_id=r['facility_id'],node=r['node_id'],persons_h=r['persons_h'],concurrent=r['concurrent'],opening_min=r['opening_min'],geometry_screen_pass=r['pass'],actual_operation_verified=False,interior_lift=il))
 assert projected==q['facilities']
maps={v:{p['hub_id']:{e['id']:e for e in p['edges']} for p in read(f)['pilots']} for v,f in [(124,BASE/'w124-daily/access-adapted.json'),(125,P/'access-adapted.json'),(126,P/'access-pruned-adapted.json')]}
old=read(BASE/'w124-daily/comparison-summary.json');ref={(r['hub_id'],r['scenario']):r for r in old['rows']}
count=0;evt=0;ig=0;switch=0;manifest={}
outcats=['out_admitted','out_no_path','out_edge_queue','out_travel_end','out_facility_queue']
retcats=['home_returned','return_no_path','return_edge_queue','return_travel_end','return_gate_queue','activity_end']
for tag in ['comparison','extra','operations','pruned-operations']:
 raw=gzip.decompress((P/(tag+'.json.gz')).read_bytes());a=json.loads(raw);s=read(P/(tag+'-summary.json'));assert hashlib.sha256(raw).hexdigest()==s['raw_sha256']
 for n,h in a['source_sha256'].items():assert sha(BASE/n)==h,(tag,n,h)
 for r in a['results']:
  h=r['hub_id'];sc=r['parameters'];t=r['totals'];v=sc['access_version'];E=maps[v][h]
  assert t['requested_tours']==sum(t[c] for c in outcats)
  assert t['out_admitted']==sum(t[c] for c in retcats)
  assert sum(x['requested_tours'] for x in r['by_profile'].values())==t['requested_tours']
  assert sum(x['home_returned'] for x in r['by_profile'].values())==t['home_returned']
  for p in r['by_profile'].values():assert p['requested_tours']==sum(p[c] for c in outcats) and p['out_admitted']==sum(p[c] for c in retcats)
  if r['scenario'].startswith('W124_combined'):
   assert r['totals']==ref[h,r['scenario'].replace('W124_','')]['totals']
   assert r['by_profile']==ref[h,r['scenario'].replace('W124_','')]['by_profile']
  seen=set();boarding=collections.Counter()
  dis={q['edge_id'] for q in sc.get('disabled_power_refs',[]) if q['hub_id']==h}
  for e in r['lift_events']:
   j=E[e['edge']];tm=e['departure_tick'];key=(e['edge'],tm)
   assert e['edge'] not in dis and not sc.get('lift_outage')
   assert key not in seen;seen.add(key);hd=j['lift_direction_headway_ticks'];opening=j['lift_opening_min']
   assert (tm-opening[0]*12)%hd==(0 if e['from_node']==j['a'] else hd//2)
   assert e['arrival_tick']-tm==j['lift_travel_ticks']<=hd//2 and e['arrival_tick']<=opening[1]*12
   assert e['boarded']<=math.floor(j['lift_cabin_capacity']*sc.get('lift_capacity_factor',sc['edge_capacity']))
   assert not any(x*12<=tm<y*12 for x,y in sc.get('lift_shutdown_windows_min',[]))
   boarding[e['edge']]+=e['boarded'];evt+=1
  assert sum(boarding.values())==sum(x['boardings'] for x in r['lift_service'].values())
  F={f['id']:f for f in r['facility_allocations']};b=collections.Counter()
  for e in r['indoor_lift_events']:
   l=F[e['facility_id']]['interior_lift'];k=e['facility_id'],e['tick'];b[k]+=e['people'];assert e['tick']%l['cycle_ticks']==0 and b[k]<=l['cabin_capacity'];ig+=1
  for fid,peak in r['ground_stepfree_peak'].items():assert peak<=F[fid]['interior_lift']['ground_floor_slots']
  for p in r.get('choice_switches',[]):
   assert sc.get('same_role_fallback') and F[p['from_facility']]['role']==F[p['to_facility']]['role']==p['role'] and F[p['to_facility']]['persons_h']>0
   switch+=p['persons']
  count+=1
 manifest[tag]={'compressed_sha256':sha(P/(tag+'.json.gz')),'raw_sha256':hashlib.sha256(raw).hexdigest(),'raw_size':len(raw),'rows':len(a['results'])}
result={'status':'PASS conditional numeric model, no actual operation verified','source_hashes_and_exact_metadata_projection_match':True,'rows':count,'lift_events_audited':evt,'indoor_gate_events_audited':ig,'same_role_switch_people':switch,'all_admission_return_profile_conservation':True,'W124_0_10_20_full_counter_exact':True,'manifest':manifest}
(P/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
