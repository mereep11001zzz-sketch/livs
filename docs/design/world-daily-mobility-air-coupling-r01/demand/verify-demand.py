"""Independent contract check and mutation controls for the synthetic demand record."""
import json,pathlib,copy,collections,math,numpy as np,hashlib
O=pathlib.Path('w123-demand');q=json.load(open(O/'pilot-demand.json'));manifest={x['hub_id']:x for x in json.load(open('w123-common/pilot-manifest.json'))['pilots']};B=pathlib.Path('w121-recovered');pop=np.load(B/'population/population-candidate.npz');U=pop['urban_population'].ravel();R=pop['rural_population'].ravel();roles=q['roles'];zones=['R1','R2','R3','R4'];totals=[]
def verify(x):
 m=manifest[x['hub_id']];i=x['anchor_cell_id'];n=x['native_urban_resident_count']
 assert i==m['old_anchor_cell_id'] and n==int(U[i])==m['old_anchor_urban'] and x['native_rural_resident_count_excluded_unchanged']==int(R[i]) and x['alt_candidate_cell_id']==m['alt_candidate_cell_id']
 assert x['alt_candidate_urban_excluded_unchanged']==m['alt_candidate_urban_not_in_pilot'] and x['alt_candidate_rural_excluded_unchanged']==m['alt_candidate_rural_not_in_pilot']
 assert sum(x['residents_by_zone'].values())==n
 assert x['city_name'] is None and x['city_history'] is None and set(x['residents_by_zone'])==set(zones)
 groups=x['base_activity_ledger']['groups_by_zone']
 for z in zones:
  a=x['age_by_zone'][z];g=groups[z];assert sum(a.values())==x['residents_by_zone'][z]==sum(int(k)*v for k,v in x['hypothetical_households_size_counts_by_zone'][z].items())
  assert 0<=g['students']<=a['6_17'] and 0<=g['local_workers']+g['external_workers']<=a['18_64']
  assert sum(g[k] for k in ['students','local_workers','external_workers','home_primary'])==x['residents_by_zone'][z]
  assert sum(g[k] for k in ['home_primary_shop','home_primary_clinic','never_departed'])==g['home_primary']
 tr=x['trips'];seen=set();b=collections.defaultdict(list)
 for a in tr:
  assert a['trip_id'] not in seen;seen.add(a['trip_id']);b[a['cohort_id']].append(a)
  assert a['persons']>0 and isinstance(a['persons'],int) and isinstance(a['departure_hour'],int) and 0<=a['departure_hour']<24 and a['hour']==a['departure_hour']
  if a['direction']=='outbound':assert a['origin'] in zones and a['destination'] in roles
  else:assert a['direction']=='return' and a['origin'] in roles and a['destination'] in zones
 for k,pair in b.items():
  assert len(pair)==2;a,z=sorted(pair,key=lambda t:t['departure_hour'])
  assert a['direction']=='outbound' and z['direction']=='return' and a['origin']==z['destination'] and a['destination']==z['origin'] and a['persons']==z['persons'] and a['departure_hour']<z['departure_hour']
 # A separate event replay checks conservation after every simultaneous departure/return bucket.
 state={**x['residents_by_zone'],**dict.fromkeys(roles,0)};peak=dict.fromkeys(roles,0)
 for hr in range(24):
  req=[a for a in tr if a['departure_hour']==hr];delta=collections.Counter()
  for a in req:delta[a['origin']]-=a['persons'];delta[a['destination']]+=a['persons']
  for k,v in delta.items():state[k]+=v
  assert all(v>=0 for v in state.values()) and sum(state.values())==n
  assert x['base_activity_ledger']['hourly_activity_conservation'][hr]['population_by_location']==state
  for role in roles:peak[role]=max(peak[role],state[role])
 assert all(state[z]==x['residents_by_zone'][z] for z in zones) and all(state[k]==0 for k in roles)
 first=sum(a['persons'] for a in tr if a['direction']=='outbound');legs=sum(a['persons'] for a in tr)
 assert legs==2*first==x['base_activity_ledger']['trip_person_movements']
 assert first+x['base_activity_ledger']['never_departed_residents']==n
 for k,f in x['facilities'].items():
  arr=[sum(a['persons'] for a in tr if a['destination']==k and a['departure_hour']==hr) for hr in range(24)];dep=[sum(a['persons'] for a in tr if a['origin']==k and a['departure_hour']==hr) for hr in range(24)]
  assert arr==f['arrivals_by_hour'] and dep==f['departures_by_hour'] and sum(arr)==sum(dep)
  throughput=max(a+b for a,b in zip(arr,dep));assert f['capacity_persons_per_hour']==math.ceil(throughput/.8)
  if k!='TRANSIT':assert f['capacity_concurrent_persons']==math.ceil(peak[k]/.8)
  else:assert f['capacity_concurrent_persons'] is None and f['external_persons_peak']==peak[k]
  for scenario,queue in x['queue_sensitivity_at_fixed_base_capacity'].items():
   ledger=queue[k]['ledger'];pp=0;mx=0;area=0
   for hr,row in enumerate(ledger):
    assert row['hour']==hr and row['served_entrance_movements']==min(pp+row['requested_entrance_movements'],f['capacity_persons_per_hour'])
    pp+=row['requested_entrance_movements']-row['served_entrance_movements'];assert pp==row['pending_entrance_movements']>=0;mx=max(mx,pp);area+=pp
   assert mx==queue[k]['max_hour_end_pending_movements'] and pp==queue[k]['day_end_pending_movements'] and area==queue[k]['pending_movement_hours']
 return n,legs,first,n-first
for x in q['pilots']:totals.append(verify(x))
# Each malformed planning ledger is required to fail, not normalize itself.
base=q['pilots'][0];cases={}
def mutate(name,fn,row=base):
 x=copy.deepcopy(row);fn(x)
 try:verify(x)
 except (AssertionError,KeyError,TypeError):cases[name]='REJECTED_AS_EXPECTED';return
 raise AssertionError('negative accepted: '+name)
mutate('missing_return_leg',lambda x:x['trips'].pop())
mutate('duplicate_trip_id',lambda x:x['trips'].append(copy.deepcopy(x['trips'][0])))
mutate('nonmatching_return_person_count',lambda x:x['trips'][-1].__setitem__('persons',x['trips'][-1]['persons']+1))
mutate('resident_double_count',lambda x:x['residents_by_zone'].__setitem__('R1',x['residents_by_zone']['R1']+1))
mutate('negative_hour',lambda x:x['trips'][0].__setitem__('departure_hour',-1))
mutate('incomplete_hour_conservation',lambda x:x['base_activity_ledger']['hourly_activity_conservation'][0]['population_by_location'].__setitem__('R1',0))
mutate('capacity_below_formula',lambda x:x['facilities']['WORK'].__setitem__('capacity_persons_per_hour',0))
mutate('queue_illegal_service',lambda x:x['queue_sensitivity_at_fixed_base_capacity']['high']['WORK']['ledger'][0].__setitem__('served_entrance_movements',999999))
alt=next(x for x in q['pilots'] if x['hub_id']=='N21-U05')
mutate('include_alt_residents',lambda x:x.__setitem__('native_urban_resident_count',x['native_urban_resident_count']+x['alt_candidate_urban_excluded_unchanged']),alt)
mutate('claim_city_history',lambda x:x.__setitem__('city_history','invented'))
# Re-read the separately emitted sensitivity episodes, paired and population conserving.
sensitivity=json.load(open(O/'pilot-demand-sensitivity-episodes.json'));sens_checks=[]
for base in q['pilots']:
 hid=base['hub_id'];n=base['native_urban_resident_count']
 for scenario,rec in sensitivity[hid].items():
  expected=base['sensitivity'][scenario];assert rec['facilities']==expected['facilities'] and rec['trip_person_movements']==expected['trip_person_movements']
  episodes={x['cohort_id']:x for x in rec['episodes']};assert len(episodes)==len(rec['episodes']);pairs=collections.defaultdict(list)
  for tr in rec['trips']:pairs[tr['cohort_id']].append(tr)
  assert set(episodes)==set(pairs)
  for id,e in episodes.items():
   a,b=sorted(pairs[id],key=lambda x:x['departure_hour']);assert len(pairs[id])==2
   assert a['origin']==e['origin_zone']==b['destination'] and a['destination']==e['role']==b['origin'] and a['persons']==b['persons']==e['persons'] and a['departure_hour']==e['departure_hour']<b['departure_hour']==e['return_departure_hour']
  state={**base['residents_by_zone'],**dict.fromkeys(roles,0)}
  for hr in range(24):
   for tr in [x for x in rec['trips'] if x['departure_hour']==hr]:state[tr['origin']]-=tr['persons'];state[tr['destination']]+=tr['persons']
   assert sum(state.values())==n and all(v>=0 for v in state.values())
  assert all(state[z]==base['residents_by_zone'][z] for z in zones) and all(state[k]==0 for k in roles)
  assert sum(x['persons'] for x in rec['episodes'])+rec['never_departed_residents']==n
  sens_checks.append({'hub_id':hid,'scenario':scenario,'trip_person_legs':rec['trip_person_movements'],'unique_no_departure':rec['never_departed_residents']})
summary={'all_six_valid':True,'low_high_episode_records_independently_verified':sens_checks,'mutation_controls':cases,'source_counts_urban_rural':[q['global_pilot_urban_total'],q['global_pilot_rural_excluded_total']],'unique_activity_episode_residents':sum(x[2] for x in totals),'out_and_return_person_legs':sum(x[1] for x in totals),'never_departed_residents':sum(x[3] for x in totals),'population_not_reassigned':True,'queue_sensitivity':{}}
for s in ['low','base','high']:
 allq=[v for x in q['pilots'] for v in x['queue_sensitivity_at_fixed_base_capacity'][s].values()]
 summary['queue_sensitivity'][s]={'role_case_count':len(allq),'cases_with_hourly_pending':sum(v['max_hour_end_pending_movements']>0 for v in allq),'cases_with_day_end_pending':sum(v['day_end_pending_movements']>0 for v in allq),'total_movement_hours_pending':sum(v['pending_movement_hours'] for v in allq),'concurrent_slots_shortfall_cases':sum((v['peak_concurrent_slots_shortfall'] or 0)>0 for v in allq)}
(O/'demand-verification.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
