"""Synthetic planning demand on unchanged W105 urban count; not an observed census or realized occupancy."""
import json,pathlib,numpy as np,hashlib,math,sys
B=pathlib.Path('w121-recovered');O=pathlib.Path('w123-demand')
H={q['hub_id']:q for q in json.load(open(B/'routes-source/hubs.json'))};P=np.load(B/'population/population-candidate.npz');U=P['urban_population'].ravel();R=P['rural_population'].ravel()
IDS=['N08-U01','N15-U01','N18-U04','N21-U05','N25-U02','N02-U05']
manifest={x['hub_id']:x for x in json.load(open('w123-common/pilot-manifest.json'))['pilots']}
labels={'N08-U01':'ミナシロ（日本モチーフ）','N15-U01':'アデルム（リビアモチーフ）','N18-U04':'ムヴァリ（コンゴ民主共和国モチーフ）','N21-U05':'アーヴェリア（米国モチーフ）','N25-U02':'ケルナヤ（ペルーモチーフ）','N02-U05':'オルザーン（アフガニスタン・イランモチーフ）'}
Z=['R1','R2','R3','R4'];roles=['WORK','SCHOOL','SHOP','CLINIC','TRANSIT']
# Planning scenarios deliberately neutral across regions: no demographic or cultural claim.
scenarios={'low':{'employment_share_working_age':.55,'school_attendance_share_6_17':.80,'external_worker_share':.18,'shopping_daily_share':.12,'clinic_daily_share':.008,'capacity_target_utilization':.8},
'base':{'employment_share_working_age':.65,'school_attendance_share_6_17':.90,'external_worker_share':.25,'shopping_daily_share':.20,'clinic_daily_share':.015,'capacity_target_utilization':.8},
'high':{'employment_share_working_age':.75,'school_attendance_share_6_17':.95,'external_worker_share':.35,'shopping_daily_share':.30,'clinic_daily_share':.025,'capacity_target_utilization':.8}}
ages=['0_5','6_17','18_64','65_plus'];age_weights=[8,17,60,15];zone_weights=[25,25,25,25]
def partition(n,weights):
 w=np.array(weights,dtype=float);q=n*w/w.sum();a=np.floor(q).astype(int);rem=n-int(a.sum());order=sorted(range(len(q)),key=lambda k:(-(q[k]-a[k]),k));a[order[:rem]]+=1;assert int(a.sum())==n;return a.tolist()
def rounded(n,x):return int(math.floor(n*x+.5))
def household_sizes(n):
 # synthetic household occupancy grouping target; integer residents exactly conserved, no kinship inference.
 # Cyclic order allows 1–5-person examples without pretending to recover actual family relationships.
 seq=[2,3,1,4,2,3,5,2,1,4];out={str(k):0 for k in range(1,6)};i=0
 while n:
  k=min(n,seq[i%len(seq)]);out[str(k)]+=1;n-=k;i+=1
 return out
def simulate(hid,pop,zone_counts,age_by_zone,params):
 trips=[];visits=[];groups={};cc=0
 # all initial occupants at own R zone; trip groups disjoint within a period. Errands deliberately assigned to home-primary cohort.
 def episode(z,d,n,dep,ret,who):
  nonlocal cc
  if n==0:return
  cc+=1;cid=f'{hid}:{z}:{d}:{cc:03}'
  visits.append({'cohort_id':cid,'origin_zone':z,'role':d,'persons':int(n),'departure_hour':dep,'return_departure_hour':ret,'resident_cohort':who})
  for a,b,t,direction in [(z,d,dep,'outbound'),(d,z,ret,'return')]:
   trips.append({'trip_id':cid+('O' if direction=='outbound' else 'R'),'cohort_id':cid,'origin':a,'destination':b,'persons':int(n),'departure_hour':int(t),'hour':int(t),'direction':direction})
 for iz,z in enumerate(Z):
  age=age_by_zone[z];n=zone_counts[z];stu=rounded(age['6_17'],params['school_attendance_share_6_17']);workers=rounded(age['18_64'],params['employment_share_working_age']);external=rounded(workers,params['external_worker_share']);local=workers-external
  home=n-stu-workers;assert home>=0
  # Local work 2 waves; school 2; transit 2. Return after independent day.
  for k,v in enumerate(partition(local,[55,45])): episode(z,'WORK',v,7+k,16+k,'local_worker')
  for k,v in enumerate(partition(stu,[65,35])):episode(z,'SCHOOL',v,7+k,14+k,'student')
  for k,v in enumerate(partition(external,[65,35])):episode(z,'TRANSIT',v,6+k,17+k,'external_worker')
  # Same residents in home-primary population may have two non-overlapping errands.
  # Shop/clinic assigned as distinct subcohorts where possible; clinic <= available home-primary group after shopping.
  shop=min(home,rounded(n,params['shopping_daily_share']));clinic=min(home-shop,rounded(n,params['clinic_daily_share']))
  for k,v in enumerate(partition(shop,[45,35,20])):episode(z,'SHOP',v,[10,16,19][k],[11,17,20][k],'home_primary_shop')
  for k,v in enumerate(partition(clinic,[60,40])):episode(z,'CLINIC',v,9+2*k,10+2*k,'home_primary_clinic')
  groups[z]={'students':stu,'local_workers':local,'external_workers':external,'home_primary':home,'home_primary_shop':shop,'home_primary_clinic':clinic,'never_departed':home-shop-clinic}
  assert stu+local+external+home==n
 trips.sort(key=lambda x:(x['departure_hour'],x['trip_id']))
 # Event ledger at integer hours, departures modeled into abstract activity buckets, not measured travel or real occupancy.
 states={z:zone_counts[z] for z in Z}|{r0:0 for r0 in roles};history=[]
 for hr in range(24):
  for tr in [tr for tr in trips if tr['departure_hour']==hr]:
   states[tr['origin']]-=tr['persons'];states[tr['destination']]+=tr['persons']
  assert all(n>=0 for n in states.values()) and sum(states.values())==pop
  history.append({'hour':hr,'population_by_location':dict(states),'TRANSIT_role_includes_offsite_not_gate_occupancy':True})
 assert all(states[z]==zone_counts[z] for z in Z) and all(states[r0]==0 for r0 in roles)
 facilities={}
 for role in roles:
  arrival=[sum(tr['persons'] for tr in trips if tr['destination']==role and tr['departure_hour']==hr) for hr in range(24)]
  departure=[sum(tr['persons'] for tr in trips if tr['origin']==role and tr['departure_hour']==hr) for hr in range(24)]
  peak=max(x['population_by_location'][role] for x in history)
  throughput=max(a+b for a,b in zip(arrival,departure))
  maxin=max(arrival);maxout=max(departure);util=params['capacity_target_utilization']
  rec={'role_id':role,'planning_only':True,'daily_arriving_persons':sum(arrival),'daily_leaving_persons':sum(departure),'arrivals_by_hour':arrival,'departures_by_hour':departure,'planned_peak_arrivals_persons_per_hour':maxin,'planned_peak_departures_persons_per_hour':maxout,'planned_peak_entrance_movements_per_hour':throughput,'capacity_persons_per_hour':int(math.ceil(throughput/util)),'planned_peak_concurrent_activity_persons':peak,'capacity_concurrent_persons':int(math.ceil(peak/util)) if role!='TRANSIT' else None,'target_utilization':util,'capacity_verified_actual':False}
  rec['capacity_unit']={'WORK':'workplaces / entrance movements','SCHOOL':'student seats / entrance movements','SHOP':'concurrent shopping visits / entrance movements','CLINIC':'concurrent clinic-visit slots / entrance movements','TRANSIT':'gate/boarding/arrival movements per hour; external stays are excluded from terminal occupancy'}[role]
  if role=='CLINIC':rec.update(staffed_slots_required_if_one_hour_visit=rec['capacity_concurrent_persons'],clinical_staff_or_service_mix_verified=False)
  if role=='TRANSIT':rec['planned_peak_concurrent_activity_persons']=None;rec['external_persons_peak']=peak
  facilities[role]=rec
 assert all(facilities[x]['daily_arriving_persons']==facilities[x]['daily_leaving_persons'] for x in roles)
 return {'parameters':params,'groups_by_zone':groups,'trips':trips,'episodes':visits,'hourly_activity_conservation':history,'facilities':facilities,'trip_person_movements':sum(q['persons'] for q in trips),'outbound_person_movements':sum(q['persons'] for q in trips if q['direction']=='outbound'),'never_departed_residents':sum(x['never_departed'] for x in groups.values())}
pilots=[];sensitivity_episodes={}
for hid in IDS:
 q=H[hid];m=manifest[hid];i=q['cell_id'];pop=int(U[i]);assert pop==q['urban_at_cell']==m['old_anchor_urban'] and i==m['old_anchor_cell_id'] and int(R[i])==m['old_anchor_rural_excluded'];counts=dict(zip(Z,partition(pop,zone_weights)));az={z:dict(zip(ages,partition(counts[z],age_weights))) for z in Z};house={z:household_sizes(counts[z]) for z in Z}
 assert all(sum(int(k)*v for k,v in house[z].items())==counts[z] for z in Z)
 result={n:simulate(hid,pop,counts,az,params) for n,params in scenarios.items()}
 row={'hub_id':hid,'country_id':q['country_id'],'country_reference':m['country_name_ja']+'（'+m['country_reference_names_ja']+'モチーフ）','city_name':None,'city_history':None,'alt_candidate_cell_id':m['alt_candidate_cell_id'],'alt_candidate_urban_excluded_unchanged':m['alt_candidate_urban_not_in_pilot'],'alt_candidate_rural_excluded_unchanged':m['alt_candidate_rural_not_in_pilot'],'catchment_urban_excluded_except_anchor':m['catchment_urban_excluded_except_anchor'],'anchor_cell_id':i,'native_urban_resident_count':pop,'native_rural_resident_count_excluded_unchanged':int(R[i]),'residents_by_zone':counts,'age_by_zone':az,'hypothetical_households_size_counts_by_zone':house,'design_scope':'All four subzones logically within original cell urban count. No relocation to alternate terrain/service point. Not actual city occupancy or demographics.','trips':result['base']['trips'],'facilities':result['base']['facilities'],'base_activity_ledger':{k:v for k,v in result['base'].items() if k not in ('trips','facilities')},'sensitivity':{n:{k:v for k,v in x.items() if k not in ('trips','episodes','hourly_activity_conservation')} for n,x in result.items() if n!='base'}}
 tests={}
 for scen,x in result.items():
  t0={}
  for role in roles:
   f=x['facilities'][role];base=result['base']['facilities'][role];cap=base['capacity_persons_per_hour'];queue=0;maxq=0;sum_wait=0;trace=[]
   for hr,(a,d) in enumerate(zip(f['arrivals_by_hour'],f['departures_by_hour'])):
    request=a+d;serve=min(queue+request,cap);queue+=request-serve;maxq=max(maxq,queue);sum_wait+=queue;trace.append({'hour':hr,'requested_entrance_movements':request,'served_entrance_movements':serve,'pending_entrance_movements':queue})
   concurrent=None if role=='TRANSIT' else max(0, f['planned_peak_concurrent_activity_persons']-base['capacity_concurrent_persons'])
   t0[role]={'base_capacity_persons_per_hour':cap,'max_hour_end_pending_movements':maxq,'day_end_pending_movements':queue,'pending_movement_hours':sum_wait,'peak_concurrent_slots_shortfall':concurrent,'ledger':trace}
  tests[scen]=t0
 row['queue_sensitivity_at_fixed_base_capacity']=tests
 pilots.append(row)
 sensitivity_episodes[hid]={n:{'episodes':x['episodes'],'trips':x['trips'],'facilities':x['facilities'],'trip_person_movements':x['trip_person_movements'],'never_departed_residents':x['never_departed_residents']} for n,x in result.items() if n!='base'}
out={'status':'SYNTHETIC demand and capacity design; actual facilities, ages, occupancy and travel not verified','schema_version':'W123-demand-v1','native_grid_source':'W105 population-candidate.npz and global/hubs.json','source_sha256':{str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in [B/'population/population-candidate.npz',B/'routes-source/hubs.json',pathlib.Path('w123-common/pilot-manifest.json')]},'primary_parameters':{'residence_zone_weights':dict(zip(Z,zone_weights)),'age_weights':dict(zip(ages,age_weights)),'scenario':scenarios,'time_basis':'24 game-world hours in illustrative weekday; not real-time schedule','household_rule':'integer illustrative cycle 2,3,1,4,2,3,5,2,1,4 persons; no claimed family relationships','capacity_method':'ceil simulated design-hour peak / 0.8 target utilization; 25% margin above demand. 0.8 is explicit planning choice not code standard. Simultaneous occupant capacity separate from entrance throughput and physically designed building capacity.'},'roles':roles,'pilots':pilots,'global_pilot_urban_total':sum(q['native_urban_resident_count'] for q in pilots),'global_pilot_rural_excluded_total':sum(q['native_rural_resident_count_excluded_unchanged'] for q in pilots),'population_reallocated':False,'queue_design':'Hourly aggregate entrance-movement FIFO screen: arrivals + departures are movement requests, served=min(backlog+requests, base entrance capacity), carry backlog. No per-person travel time, no simulated occupancy after delay; concurrent shortfall is a separate warning, not resolved by gate throughput. External TRANSIT state excluded from gate occupancy. Capacity shortfall means unmet design requirement, never deleting or teleporting residents.'}
if '--sensitivity-only' not in sys.argv:(O/'pilot-demand.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
(O/'pilot-demand-sensitivity-episodes.json').write_text(json.dumps(sensitivity_episodes,ensure_ascii=False,indent=2)+'\n')
print('pilot urban/rural',out['global_pilot_urban_total'],out['global_pilot_rural_excluded_total'])
for x in pilots: print(x['hub_id'],x['native_urban_resident_count'],x['base_activity_ledger']['trip_person_movements'],x['base_activity_ledger']['never_departed_residents'],{k:(v['capacity_concurrent_persons'],v['capacity_persons_per_hour']) for k,v in x['facilities'].items()})
