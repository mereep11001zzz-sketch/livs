import csv,json,hashlib,collections,importlib.util,gzip,io,math
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent
def C(p):
 with (gzip.open(p,'rt') if str(p).endswith('.gz') else open(p)) as fp:return list(csv.DictReader(fp))
def J(p):return json.load(open(p))
old_path=W/'w136-district/build.py'
if not old_path.exists():old_path=next(W.parent.glob('*/w136-district/build.py'))
old_result=old_path.parent/'results.json'
spec=importlib.util.spec_from_file_location('w136baseline',old_path);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
f=base.f;events=base.events;source=base.source;old=J(old_result)
HORIZON=56
FOOD_MASS_UNITS=('meal','raw','ready','packed','drink','cereal_g')
nodes=['D-HOME','D-STORE','D-CLINIC','D-WORK','D-SCHOOL','D-SERVICE']
# rates/capacity entirely artificial. Base 3 planned home meals ready + 2 packed.
def execute(name,cfg):
 HORIZON=cfg.get('horizon',56);assert HORIZON%14==0;reserve=cfg.get('reserve',False);quarters=cfg['quotas'];assert len(quarters)==HORIZON//14;assert all(m>=0 and w>=0 for m,w in quarters);stock=collections.defaultdict(int);lots={};log=[];daily=[];queue=[];orders=set();sinks=collections.Counter();initial=collections.Counter();lot_initial=collections.Counter();lot_sinks=collections.Counter();reservations={};facility_records=[];vehicle_records=[];pending_cereal=[];cereal_orders=set();service_recovery=[];clinical_cases={};clinical_events=[];staff_intervals=[];clinical_pending=[]
 caps={('DEPOT','meal'):cfg.get('depot_meal_cap',192),('D-STORE','meal'):48,('D-HOME','raw'):30,('D-HOME','ready'):30,('D-HOME','packed'):12,('D-SERVICE','meal'):48,('DEPOT','drink'):cfg.get('depot_drink_cap',96),('D-STORE','drink'):24,('D-HOME','drink'):24,('TANK','water'):cfg.get('water_tank_cap_l',600 if reserve else 220),('CABINET','power'):cfg.get('cabinet_cap_wh',7500 if reserve else 2500)}
 for n in nodes:
  caps[n,'water']=40 if n=='D-HOME' else 20
  caps[n,'power']=1000
 def init(n,u,q):
  stock[n,u]+=q;initial[u]+=q
  if u in FOOD_MASS_UNITS and q:
   lots[n,u]=[(f'init:{n}:{u}',q)];lot_initial[f'init:{n}:{u}']+=q
 for ss,(meal,water) in enumerate(quarters):
  init(f'FUTURE:{ss}','meal',meal);init(f'FUTURE:{ss}','drink',cfg.get('quarter_drink_caps',[54]*4)[ss%len(cfg.get('quarter_drink_caps',[54]*4))]);init(f'FUTURE:{ss}','water',water)
 road_water_caps=cfg.get('road_water_caps_l');
 if road_water_caps is not None:
  assert len(road_water_caps)==HORIZON//14 and all(isinstance(q,int) and q>=0 for q in road_water_caps)
  for ss,q in enumerate(road_water_caps):init(f'FUTURE_ROAD:{ss}','water',q)
 cereal_caps=cfg.get('cereal_caps_g');
 if cereal_caps is not None:
  assert len(cereal_caps)==HORIZON//14 and all(isinstance(q,int) and q>=0 for q in cereal_caps)
  for ss,q in enumerate(cereal_caps):init(f'FUTURE:{ss}','cereal_g',q)
  caps['DEPOT','cereal_g']=cfg.get('cereal_depot_capacity_g',44800)
  init('DEPOT','cereal_g',cfg.get('initial_cereal_g',0))
 daily_inputs=cfg.get('physical_daily_inputs');
 if daily_inputs is not None:
  assert len(daily_inputs)==HORIZON and all(all(isinstance(x,int) and x>=0 for x in r) for r in daily_inputs)
  for d,(g,pl,rl) in enumerate(daily_inputs):
   init(f'FUTURE_DAY:{d}','cereal_g',g);init(f'FUTURE_DAY:{d}','water',pl);init(f'FUTURE_DAY_ROAD:{d}','water',rl)
 init('GRID','power',HORIZON*2500)
 for n,u,q in [('DEPOT','meal',96 if reserve else 48),('DEPOT','drink',24 if reserve else 12),('D-STORE','meal',24),('D-STORE','drink',9),('D-HOME','raw',3),('D-HOME','ready',3),('D-HOME','packed',2),('D-SERVICE','meal',16),('TANK','water',cfg.get('initial_tank_l',600 if reserve else 200)),('CABINET','power',cfg.get('initial_cabinet_wh',7500 if reserve else 2500))]:init(n,u,q)
 unit=lambda u:'meal_equiv' if u in ('meal','raw','ready','packed') else u
 def record(day,minute,action,frm,to,u,q,status='ok',lotids='',reason='',actor=''):
  log.append(dict(scenario=name,day=day,minute=minute,world_us=str((day*1440+minute)*60000000),action=action,actor=actor,source=frm,destination=to,unit=unit(u),quantity=q,status=status,lot_ids=lotids,reason=reason))
 def move(day,t,action,a,b,u,q,ou=None,exact=True):
  if q==0:return 0
  ou=ou or u;possible=min(q,stock[a,u],caps.get((b,ou),10**9)-stock[b,ou])
  if exact and possible!=q or possible<=0:
   record(day,t,action,a,b,u,q,'blocked',reason='stock_or_capacity');return 0
  ids=[]
  if unit(u) in ('meal_equiv','drink','cereal_g'):
   src=lots.setdefault((a,u),[]);dst=lots.setdefault((b,ou),[]);left=possible
   while left:
    lid,n=src.pop(0);k=min(n,left)
    if n>k:src.insert(0,(lid,n-k))
    dst.append((lid,k));ids.append(f'{lid}={k}');left-=k
  stock[a,u]-=possible;stock[b,ou]+=possible
  record(day,t,action,a,b,u,possible,lotids=';'.join(ids));return possible
 def consume(day,t,n,u,q,act,actor=''):
  if stock[n,u]<q:
   record(day,t,act,n,'CONSUMED',u,q,'blocked',reason='stock',actor=actor);return False
  ids=[]
  if unit(u) in ('meal_equiv','drink','cereal_g'):
   src=lots[n,u];left=q
   while left:
    lid,k=src.pop(0);used=min(k,left);left-=used;ids.append(f'{lid}={used}');lot_sinks[lid]+=used
    if k>used:src.insert(0,(lid,k-used))
  stock[n,u]-=q;sinks[unit(u)]+=q;record(day,t,act,n,'CONSUMED',u,q,lotids=';'.join(ids),actor=actor);return True
 def supply(day,t,n,u,q,act,actor=''):
  upstream='TANK' if u=='water' else 'CABINET'
  move(day,t,'distribution',upstream,n,u,max(0,q-stock[n,u]),exact=False) if stock[n,u]<q else None
  return consume(day,t,n,u,q,act,actor)
 # atomic cook/prep checks use upstream+local before consuming.
 def cook(day,t,nmeals,targets,act,water,power):
  if stock['D-HOME','raw']<nmeals or stock['TANK','water']+stock['D-HOME','water']<water or stock['CABINET','power']+stock['D-HOME','power']<power:
   record(day,t,act,'D-HOME','D-HOME','meal',nmeals,'blocked',reason='recipe_resource');return
  assert supply(day,t,'D-HOME','water',water,act+':water')
  assert supply(day,t,'D-HOME','power',power,act+':power')
  for target,n in targets:assert move(day,t,act,'D-HOME','D-HOME','raw',n,target)==n
 def totals():
  v=collections.Counter();lot_current=collections.Counter()
  for (n,u),q in stock.items():
   assert q>=0 and q<=caps.get((n,u),10**9)
   if unit(u) in ('meal_equiv','drink','cereal_g'):assert q==sum(k for _,k in lots.get((n,u),[]))
   v[unit(u)]+=q
  for entries in lots.values():
   for lid,n in entries:lot_current[lid]+=n
  assert lot_initial==lot_current+lot_sinks,(name,lot_initial,lot_current,lot_sinks)
  return v
 start=totals()
 for day in range(HORIZON):
  d0=len(log)
  opening={k:stock[x,y] for k,x,y in [('depot_meals','DEPOT','meal'),('tank_l','TANK','water'),('cabinet_wh','CABINET','power'),('home_raw','D-HOME','raw'),('home_ready','D-HOME','ready'),('home_packed','D-HOME','packed'),('depot_cereal_g','DEPOT','cereal_g'),('external_cereal_g','EXTERNAL','cereal_g'),('external_meals','EXTERNAL','meal'),('pipe_water_remaining_l','PIPE','water'),('tanker_water_remaining_l','TANKER_SOURCE','water')]}
  opening_queue=';'.join(o[0] for o in queue);opening_cereal_queue=';'.join(o[0]+':'+str(o[2]) for o in pending_cereal)
  season=day//14+1
  year=day//56+1
  before=totals()
  # Pre-allocated finite hypothetical regional quota released at each season, not recreated or reset.
  if day%14==0:
   if day and cfg.get('physical_season_window'):
    # Source quota is not an on-site inventory. Prior unused physical inflow is unavailable in new season, but retained in accounting.
    for u,n in [('cereal_g','EXTERNAL'),('water','PIPE'),('water','TANKER_SOURCE')]:
     if stock[n,u]:move(day,0,'quota-window-expired',n,'UNAVAILABLE_PRIOR',u,stock[n,u])
   b=f'FUTURE:{day//14}'
   for u,n in [('meal','EXTERNAL'),('drink','EXTERNAL'),('cereal_g','EXTERNAL'),('water','PIPE')]:
    if stock[b,u]:move(day,0,'season-quota-release',b,n,u,stock[b,u])
   rb=f'FUTURE_ROAD:{day//14}'
   if stock[rb,'water']:move(day,0,'season-road-water-release',rb,'TANKER_SOURCE','water',stock[rb,'water'])
   record(day,0,'season-open',b,'DISTRICT','meal',0,reason='carryover_no_reset')
  if daily_inputs is not None:
   for u,n,b in [('cereal_g','EXTERNAL',f'FUTURE_DAY:{day}'),('water','PIPE',f'FUTURE_DAY:{day}'),('water','TANKER_SOURCE',f'FUTURE_DAY_ROAD:{day}')]:
    if stock[b,u]:move(day,1,'daily-regional-input-release',b,n,u,stock[b,u])
  facility_open={n:True for n in nodes};clinic_staff_on=False;service_staff_on=False;clinic_coverage_until=-1;service_gap=0
  # Candidate service availability: staff shift and resource draw, not verified service throughput.
  staff_absent=cfg.get('staff_absent',{}).get(day,[])
  ride_slot=set();backup_ride_used=0;freight_used=0;road_closed=day in cfg.get('road_days',[]);primary_slots=0 if road_closed else cfg.get('daily_primary_freight_slots',2);backup_slots=cfg.get('daily_backup_freight_slots',0) if road_closed and day in cfg.get('backup_cargo_days',[]) else 0;slots=primary_slots+backup_slots
  slots_used={'meal':0,'cereal':0,'water':0}
  def vehicle(kind,cargo,qty,capacity,minute):
   nonlocal freight_used
   assert freight_used<slots and isinstance(qty,int) and qty>=0 and qty<=capacity
   path='primary' if freight_used<primary_slots else 'backup';freight_used+=1;slots_used[kind]+=1
   vehicle_records.append(dict(scenario=name,day=day,minute=minute,vehicle_id=f'{name}:{day}:{freight_used}',route=path,kind=kind,unit=cargo,quantity=qty,capacity=capacity,actual_capacity=None))

  # dispatch fixed finite source orders every other day; FIFO delay, only one truck per morning.
  if day%2==0:
   oid=f'order:{day}';assert oid not in orders;orders.add(oid);batch=cfg.get('spring_order_batch',48) if day%56<14 else 48;drinkbatch=cfg.get('spring_drink_batch',6) if day%56<14 else 6;queue.append((oid,day,batch,drinkbatch))
  if queue:
   oid,requested,meal,drink=queue[0]
   if freight_used>=slots:record(day,300,'road-delivery','EXTERNAL','DEPOT','meal',meal,'blocked',reason='road_or_freight_slot_closed',actor=oid)
   elif stock['DEPOT','meal']+meal<=caps['DEPOT','meal'] and stock['DEPOT','drink']+drink<=caps['DEPOT','drink'] and stock['EXTERNAL','meal']>=meal and stock['EXTERNAL','drink']>=drink:
    vehicle('meal','meal_equiv',meal,max(48,cfg.get('spring_order_batch',48)),300);move(day,300,'road-delivery','EXTERNAL','DEPOT','meal',meal);move(day,300,'road-delivery','EXTERNAL','DEPOT','drink',drink)
    record(day,300,'order-completed','EXTERNAL','DEPOT','meal',0,actor=oid,reason=f'delay_days={day-requested}');queue.pop(0)
   else:record(day,300,'road-delivery','EXTERNAL','DEPOT','meal',meal,'blocked',reason='truck_or_storage_capacity',actor=oid)
  if cereal_caps is not None:
   # Separate cargo-batch sensitivity: delivered alongside road availability, not proof of truck payload or capacity sharing.
   if day%2==0:
    batch=cfg.get('cereal_delivery_batch_g',6400)
    if cfg.get('cereal_demand_driven'):
     target=cfg.get('cereal_safety_stock_g',57600) if day%56<14 else cfg.get('cereal_later_stock_g',12800)
     batch=max(0,min(batch,target-stock['DEPOT','cereal_g']-sum(o[2] for o in pending_cereal)))
    if batch:
     cid=f'cereal-order:{day}';assert cid not in cereal_orders;cereal_orders.add(cid);pending_cereal.append((cid,day,batch))
   if pending_cereal:
    cid,requested,target=pending_cereal[0]
    if freight_used>=slots:record(day,302,'cereal-delivery','EXTERNAL','DEPOT','cereal_g',target,'blocked',reason='no_vehicle_slot',actor=cid)
    elif stock['EXTERNAL','cereal_g']>0 and stock['DEPOT','cereal_g']<caps['DEPOT','cereal_g'] and (day%2==0 or cfg.get('retry_cereal_order',False)):
     sent=move(day,302,'cereal-delivery','EXTERNAL','DEPOT','cereal_g',target,exact=False)
     if sent:
      vehicle('cereal','cereal_g',sent,target,302)
      if sent==target or not cfg.get('retry_cereal_order',False):pending_cereal.pop(0)
      else:pending_cereal[0]=(cid,requested,target-sent)
    if not cfg.get('retry_cereal_order',False) and pending_cereal:pending_cereal.clear() # legacy no-backlog comparison

   for person in f['people']:consume(day,332,'DEPOT','cereal_g',400,'cereal-ration-proxy',person['id'])
  if road_water_caps is not None:
   if day not in cfg.get('water_days',[]):move(day,304,'pipe-input','PIPE','TANK','water',cfg.get('water_daily_pipe_cap_l',200),exact=False)
   payload=cfg.get('tanker_payload_l',400)
   if stock['TANKER_SOURCE','water']:
    if freight_used<slots and stock['TANK','water']<caps['TANK','water']:
     sent=move(day,305,'tanker-input','TANKER_SOURCE','TANK','water',payload,exact=False)
     if sent:vehicle('water','water_L',sent,payload,305)
    else:record(day,305,'tanker-input','TANKER_SOURCE','TANK','water',payload,'blocked',reason='freight_slot_or_capacity')
  elif cfg.get('water_tanker_mode'):
   # One discrete tanker can carry only the explicit L capacity; no allocation from regional vehicle total.
   payload=cfg.get('tanker_payload_l',400)
   if freight_used<slots and stock['PIPE','water'] and stock['TANK','water']<caps['TANK','water']:
    sent=move(day,305,'tanker-input','PIPE','TANK','water',payload,exact=False)
    if sent:vehicle('water','water_L',sent,payload,305)
   else:record(day,305,'tanker-input','PIPE','TANK','water',payload,'blocked',reason='freight_slot_or_capacity')
  elif day not in cfg.get('water_days',[]):move(day,305,'pipe-input','PIPE','TANK','water',cfg.get('water_daily_pipe_cap_l',200),exact=False)
  else:record(day,305,'pipe-input','PIPE','TANK','water',200,'blocked',reason='pipe-out')
  if day not in cfg.get('power_days',[]):move(day,310,'grid-input','GRID','CABINET','power',2500,exact=False)
  else:record(day,310,'grid-input','GRID','CABINET','power',2500,'blocked',reason='grid-out')
  # Local replenishment bounded by explicit stock; route within same fixture not physical road proof.
  move(day,320,'store-restock','DEPOT','D-STORE','meal',min(12,caps['D-STORE','meal']-stock['D-STORE','meal']),exact=False)
  move(day,320,'store-restock','DEPOT','D-STORE','drink',min(6,caps['D-STORE','drink']-stock['D-STORE','drink']),exact=False)
  move(day,321,'service-restock','DEPOT','D-SERVICE','meal',16,exact=False)
  supplemental=False
  for e in sorted(events,key=lambda x:int(x['start_min'])):
   if not supplemental and int(e['start_min'])>=1095:
    if facility_open['D-SERVICE']:consume(day,1040,'D-SERVICE','meal',16,'supplemental-meal-budget-not-actor')
    else:record(day,1040,'supplemental-meal-budget-not-actor','D-SERVICE','CONSUMED','meal',16,'blocked',reason='facility_closed')
    if facility_open['D-STORE']:move(day,1050,'supplemental-household-allocation','D-STORE','D-HOME','meal',5,'raw')
    else:record(day,1050,'supplemental-household-allocation','D-STORE','D-HOME','meal',5,'blocked',reason='facility_closed')
    supplemental=True
   t=int(e['start_min']);a=e['action'];n=e['place_id'];p=e['actor_id']
   rid=f'{day}:{p}:{a}:{e["requested_min"]}'
   assert rid not in reservations
   reservations[rid]={'scenario':name,'reservation_id':rid,'day':day,'actor':p,'action':a,'place':n,'requested':int(e['requested_min']),'start':t,'end':int(e['end_min']),'status':'observed','reason':'W131:'+e['status']}
   record(day,t,'plan-replay:'+a,n,n,'meal',0,'observed',reason='W131:'+e['status'],actor=p)
   # W131 blocked plans retained, not silently made successful.
   if e['status']!='ok':reservations[rid].update(status='original_blocked',reason=e['reason']);record(day,t,'original-blocked:'+a,n,n,'meal',0,'blocked',reason=e['reason'],actor=p);continue
   if a=='shift':
    if n in staff_absent:
     facility_open[n]=False;reservations[rid].update(status='blocked',reason='staff_absent')
    else:
     facility_open[n]=supply(day,t,n,'power',120,'shift',p)
     reservations[rid].update(status='fulfilled' if facility_open[n] else 'blocked',reason='staff_power' if facility_open[n] else 'shift_power_unavailable')
    if n=='D-CLINIC':clinic_staff_on=facility_open[n]
    if n=='D-SERVICE':service_staff_on=facility_open[n]
    record(day,t,'facility-shift',n,n,'power',0,'ok' if facility_open[n] else 'blocked',reason=reservations[rid]['reason'],actor=p)
    if n=='D-CLINIC' and clinic_staff_on:staff_intervals.append(dict(scenario=name,day=day,actor=p,workplace=n,start=t,end=int(e['end_min']),role='W131_role_candidate'))
    continue
   if a=='consult':
    case={'scenario':name,'day':day,'request_id':rid,'patient_id':p,'original_min':t,'initial':'pending','eventual':'pending','service_staff_id':'','actual_service_day':'','actual_service_min':'','wait_days':'','reason':''}
    clinical_cases[rid]=case
    # Kai role is not medical proof. Candidate credential, manager release, travel permission and live supply must ALL hold.
    if not clinic_staff_on and cfg.get('clinical_strategy')=='cover':
     kai='liv:w131-kai';ks=[r for r in reservations.values() if r['day']==day and r['actor']==kai and r['action']=='shift' and r['place']=='D-SERVICE']
     duration=math.ceil((82/next(x['speed_m_s'] for x in f['people'] if x['id']==kai))/60*12)
     dep=t-15-duration;arr=t-15;ret=t+15+duration
     permitted=cfg.get('clinic_cover_qualified',False) and cfg.get('clinic_cover_release',False) and cfg.get('clinic_cover_travel_right',False)
     gap_conflicts=[e0 for e0 in events if e0['status']=='ok' and e0['actor_id']==kai and e0['action']!='shift' and int(e0['start_min'])<ret and int(e0['end_min'])>dep]
     service_conflicts=[e0 for e0 in events if e0['status']=='ok' and e0['place_id']=='D-SERVICE' and e0['action']!='shift' and int(e0['start_min'])<ret and int(e0['end_min'])>dep]
     fit=len(ks)==1 and service_staff_on and int(ks[0]['start'])<=dep and int(ks[0]['end'])>=ret and not gap_conflicts and not service_conflicts
     # Reassign only the explicit interval and pay candidate clinic power. Do not claim whole clinic reopened.
     if permitted and fit and supply(day,arr,n,'power',60,'clinic_cover_power',kai):
      kr=ks[0];kr.update(status='partial_reassigned',reason='authorized_clinic_cover_service_gap')
      staff_intervals.extend([dict(scenario=name,day=day,actor=kai,workplace='D-SERVICE',start=int(kr['start']),end=dep,role='service-before'),dict(scenario=name,day=day,actor=kai,workplace='A>A0>X1s>C0>C',start=dep,end=arr,role='travel_candidate_82m'),dict(scenario=name,day=day,actor=kai,workplace='D-CLINIC',start=arr,end=t+15,role='qualified_cover_hypothesis'),dict(scenario=name,day=day,actor=kai,workplace='C>C0>X1s>A0>A',start=t+15,end=ret,role='travel_candidate_82m'),dict(scenario=name,day=day,actor=kai,workplace='D-SERVICE',start=ret,end=int(kr['end']),role='service-after')])
      service_gap=ret-dep;clinic_coverage_until=t+15
      record(day,dep,'clinic-cover-depart','D-SERVICE','D-CLINIC','meal',0,reason=f'82m candidate travel {duration} world min',actor=kai)
      record(day,arr,'clinic-cover-start','D-CLINIC','D-CLINIC','meal',0,reason='qualification+release+travel permission hypothesis',actor=kai)
      record(day,t+15,'clinic-cover-return','D-CLINIC','D-SERVICE','meal',0,reason=f'return {duration} world min; service absent {service_gap} min',actor=kai)
      clinical_events.append(dict(scenario=name,day=day,request_id=rid,kind='cover',actor=kai,minute=t,original_day=day,status='candidate_authorized',reason='not_verified_real_qualification'))
     else:clinical_events.append(dict(scenario=name,day=day,request_id=rid,kind='cover',actor=kai,minute=t,original_day=day,status='blocked',reason='qualification_release_permission_schedule_or_power'))
   if a in ('school','consult','purchase','ride') and not facility_open.get(n,True) and not (a=='consult' and clinic_coverage_until>=int(e['end_min'])):
    reservations[rid].update(status='blocked',reason='facility_closed')
    record(day,t,'service-request',n,n,'meal',0,'blocked',reason='facility_closed',actor=p)
    if a=='consult':
     clinical_cases[rid].update(initial='blocked',eventual='unserved',reason='facility_closed')
     if cfg.get('clinical_strategy')=='rebook' and cfg.get('clinic_rebook_consent',False):clinical_pending.append(rid);clinical_cases[rid]['eventual']='pending_rebook'
    continue
   if a=='ride':
    normalride=day not in cfg.get('ride_days',[]);alt=not normalride and backup_ride_used<cfg.get('backup_ride_reservations_per_day',0) and day in cfg.get('backup_ride_days',[]);ok=(normalride or alt) and all(k not in ride_slot for k in range(t,int(e['end_min'])))
    if ok and alt:backup_ride_used+=1;service_recovery.append((rid,'alternative_route',day,t))
    if ok:ride_slot.update(range(t,int(e['end_min'])))
    reservations[rid].update(status='fulfilled' if ok else 'blocked',reason='backup_ride_capacity' if ok and alt else 'ride_capacity' if ok else 'ride_cancelled_or_capacity')
    record(day,t,'ride-reservation',n,n,'meal',0,'ok' if ok else 'blocked',reason=reservations[rid]['reason'],actor=p)
   elif a=='meal':reservations[rid].update(status='fulfilled' if consume(day,t,'D-HOME','ready',1,'planned-meal',p) else 'blocked',reason='meal_resource')
   elif a=='lunch_packed':reservations[rid].update(status='fulfilled' if consume(day,t,'D-HOME','packed',1,'planned-packed',p) else 'blocked',reason='packed_resource')
   elif a=='wash':reservations[rid].update(status='fulfilled' if supply(day,t,n,'water',6,'wash',p) else 'blocked',reason='wash_water')
   elif a=='work':ok=supply(day,t,n,'power',(int(e['end_min'])-t)*2,'work',p);facility_open[n]=ok;reservations[rid].update(status='fulfilled' if ok else 'blocked',reason='work_power')
   elif a=='consult':
    ok=supply(day,t,n,'water',5,'consult',p);reservations[rid].update(status='fulfilled' if ok else 'blocked',reason='consult_water')
    c=clinical_cases[rid];staff='liv:w131-emi' if clinic_staff_on else 'liv:w131-kai'
    c.update(initial='fulfilled' if ok else 'blocked',eventual='fulfilled' if ok else 'unserved',service_staff_id=staff if ok else '',actual_service_day=day if ok else '',actual_service_min=t if ok else '',wait_days=0 if ok else '',reason='consult_water')
    if not ok and cfg.get('clinical_strategy')=='rebook' and cfg.get('clinic_rebook_consent',False):clinical_pending.append(rid);c['eventual']='pending_rebook'
    # Explicit next open clinic slots after the original visit. Original failed reservation remains failed.
    if ok and clinic_staff_on and cfg.get('clinical_strategy')=='rebook':
     for slot in (525,540):
      if not clinical_pending:break
      repl=clinical_pending[0];cc=clinical_cases[repl]
      # Original Ren request; same patient and on-site due preceding appointment, before next ride 600.
      same=cc['patient_id']==p and cc['day']<day
      fit=slot>=int(e['end_min']) and slot+15<=600 and all(not(int(x['start_min'])<slot+15 and int(x['end_min'])>slot) for x in events if x['actor_id']==p and x['action']!='consult' and x['status']=='ok')
      if not(same and fit):break
      if not supply(day,slot,n,'water',5,'consult_rebook_water',p):break
      clinical_pending.pop(0);cc.update(eventual='rebooked_fulfilled',service_staff_id='liv:w131-emi',actual_service_day=day,actual_service_min=slot,wait_days=day-cc['day'],reason='consent_and_original_clinician_returned_candidate')
      clinical_events.append(dict(scenario=name,day=day,request_id=repl,kind='rebook',actor='liv:w131-emi',minute=slot,original_day=cc['day'],status='fulfilled',reason='same_patient_free_slot_water_and_staff'))
      record(day,slot,'consult-rebook',n,n,'meal',0,reason=repl,actor=p)

   elif a=='school':ok=supply(day,t,n,'water',5,'school',p);reservations[rid].update(status='fulfilled' if ok else 'blocked',reason='school_water')

   elif a=='purchase' and p.endswith('-aya'):
    # original 3 food +3 drinks from store, explicit delivery to home inventory at 17:00.
    if stock[n,'meal']>=3 and stock[n,'drink']>=3 and stock['D-HOME','raw']+3<=caps['D-HOME','raw'] and stock['D-HOME','drink']+3<=caps['D-HOME','drink']:
     # carry is explicit and regularized, not charging budget.
     reservations[rid].update(status='fulfilled',reason='purchase_resource');move(day,t,'purchase','D-STORE','CARRY','meal',3);move(day,t,'purchase','D-STORE','CARRY','drink',3)
     move(day,1020,'carry-home','CARRY','D-HOME','meal',3,'raw');move(day,1020,'carry-home','CARRY','D-HOME','drink',3)
    else:reservations[rid].update(status='blocked',reason='stock_or_capacity');record(day,t,'purchase',n,'D-HOME','meal',3,'blocked',reason='stock_or_capacity',actor=p)
   elif a=='cook':cook(day,t,3,[('ready',3)],'planned-cook',4,180);reservations[rid].update(status='fulfilled' if log[-1]['status']=='ok' else 'blocked',reason='cook_resource')
  # New aggregate provisioning is not a plan/action for the 8 IDs. Remaining 16 of nominal 24 meal units.
  assert supplemental
  consume(day,1230,'D-HOME','drink',3,'household-drink-budget')
  cook(day,1290,5,[('ready',3),('packed',2)],'next-day-prep',10,300)
  # budget auxiliary service draws to bring more facilities into comparison, not physiological demand.
  for n,q in [('D-CLINIC',10),('D-WORK',15),('D-STORE',8),('D-SERVICE',16)]:supply(day,1300,n,'water',q,'aux-service')
  assert freight_used==len([v for v in vehicle_records if v['day']==day])<=slots
  end=totals()
  # At year/season boundary still no reset; staff intervals audited separately.
  spans=sorted([r for r in staff_intervals if r['day']==day and r['actor']=='liv:w131-kai'],key=lambda r:r['start']);assert all(a['end']<=b['start'] for a,b in zip(spans,spans[1:]))
  for n in nodes:facility_records.append(dict(scenario=name,day=day,facility=n,operational_candidate=facility_open[n],staff_absence_injected=n in staff_absent,actual_capacity=None))
  assert len(reservations)==(day+1)*41

  for u in start:assert start[u]==end[u]+sinks[u],(name,day,u,start[u],end[u],sinks[u])
  dl=log[d0:];log[d0:]=sorted(dl,key=lambda x:x['minute']);daily.append(dict(scenario=name,day=day,year=year,season=season,clinic_same_day_ok=sum(c['day']==day and c['initial']=='fulfilled' for c in clinical_cases.values()),clinic_rebooked_today=sum(c['eventual']=='rebooked_fulfilled' and c['actual_service_day']==day for c in clinical_cases.values()),clinic_pending=len(clinical_pending),service_staff_gap_min=service_gap,freight_slots=slots,freight_trips=freight_used,meal_trips=slots_used['meal'],cereal_trips=slots_used['cereal'],water_trips=slots_used['water'],backup_ride_ok=backup_ride_used,pending_cereal_orders=len(pending_cereal),pending_cereal_ids=';'.join(o[0]+':'+str(o[2]) for o in pending_cereal),opening_cereal_ids=opening_cereal_queue,cereal_ration_ok=sum(x['status']=='ok' for x in dl if x['action']=='cereal-ration-proxy'),cereal_g_blocked=sum(x['quantity'] for x in dl if x['action']=='cereal-ration-proxy' and x['status']=='blocked'),depot_cereal_g=stock['DEPOT','cereal_g'],external_cereal_g=stock['EXTERNAL','cereal_g'],external_meals=stock['EXTERNAL','meal'],pipe_water_remaining_l=stock['PIPE','water'],tanker_water_remaining_l=stock['TANKER_SOURCE','water'],store_meals=stock['D-STORE','meal'],home_raw=stock['D-HOME','raw'],home_ready=stock['D-HOME','ready'],home_packed=stock['D-HOME','packed'],facility_closed=sum(not v for v in facility_open.values()),ride_blocked=sum(r['status']=='blocked' and r['action']=='ride' and r['day']==day for r in reservations.values()),reservation_records=len(reservations),meal_planned_ok=sum(x['status']=='ok' for x in dl if x['action'] in ('planned-meal','planned-packed')),planned_meal_blocked=sum(x['status']=='blocked' for x in dl if x['action'] in ('planned-meal','planned-packed')),supplemental_ok=int(any(x['action']=='supplemental-meal-budget-not-actor' and x['status']=='ok' for x in dl)),water_blocked=sum(x['quantity'] for x in dl if x['unit']=='water' and x['destination']=='CONSUMED' and x['status']=='blocked'),power_blocked=sum(x['quantity'] for x in dl if x['unit']=='power' and x['destination']=='CONSUMED' and x['status']=='blocked'),depot_meals=stock['DEPOT','meal'],tank_l=stock['TANK','water'],cabinet_wh=stock['CABINET','power'],order_queue=len(queue),pending_meals=sum(o[2] for o in queue),pending_order_ids=';'.join(o[0] for o in queue),oldest_order_age_days=(day-queue[0][1]) if queue else 0,opening_queue_ids=opening_queue,**{'opening_'+k:v for k,v in opening.items()}))
 return log,daily,dict(scenario=name,initial=dict(start),end=dict(totals()),consumed=dict(sinks),unfulfilled_orders=[dict(id=o[0],requested_day=o[1],meal=o[2],drink=o[3]) for o in queue],actual_capacity=None,pending_cereal_orders=[dict(id=o[0],requested_day=o[1],grams=o[2]) for o in pending_cereal],service_recoveries=service_recovery),list(reservations.values()),facility_records,vehicle_records,list(clinical_cases.values()),clinical_events,staff_intervals
def summarize(n,ll,dd,ss,rr,ff,vv):
 return {**ss,'planned_meal_ok':sum(x['meal_planned_ok'] for x in dd),'planned_meal_blocked':sum(x['planned_meal_blocked'] for x in dd),'cereal_ration_ok':sum(x['cereal_ration_ok'] for x in dd),'cereal_unmet_g':sum(x['cereal_g_blocked'] for x in dd),'supplemental_ok_days':sum(x['supplemental_ok'] for x in dd),'direct_water_blocked_l':sum(x['water_blocked'] for x in dd),'direct_energy_blocked_wh':sum(x['power_blocked'] for x in dd),'ride_blocked':sum(x['ride_blocked'] for x in dd),'backup_ride_ok':sum(x['backup_ride_ok'] for x in dd),'facility_closed_days':sum(x['facility_closed'] for x in dd),'freight_trips':len(vv),'maximum_queue':max(x['order_queue'] for x in dd),'cereal_queue_final':dd[-1]['pending_cereal_orders']}
def repeat_cfg(cfg,years=2):
 c={**cfg,'horizon':56*years}
 for k in ('quotas','quarter_drink_caps','cereal_caps_g','road_water_caps_l'):
  if k in c and c[k] is not None:c[k]=list(c[k])*years
 for k in ('road_days','ride_days','power_days','water_days','backup_cargo_days','backup_ride_days'):
  if k in c:c[k]=[int(n)+56*y for y in range(years) for n in c[k]]
 if 'staff_absent' in c:c['staff_absent']={int(n)+56*y:v for y in range(years) for n,v in c['staff_absent'].items()}
 return c
def summarize_all(name,ll,dd,ss,rr,ff,vv,cc,ce,st):
 result={**ss,'days':len(dd),'planned_meal_ok':sum(x['meal_planned_ok'] for x in dd),'cereal_ration_ok':sum(x['cereal_ration_ok'] for x in dd),'cereal_unmet_g':sum(x['cereal_g_blocked'] for x in dd),'direct_water_blocked_l':sum(x['water_blocked'] for x in dd),'direct_energy_blocked_wh':sum(x['power_blocked'] for x in dd),'ride_blocked':sum(x['ride_blocked'] for x in dd),'facility_closed_days':sum(x['facility_closed'] for x in dd),'same_day_consult_ok':sum(x['initial']=='fulfilled' for x in cc),'consult_original_failed':sum(x['initial']=='blocked' for x in cc),'consult_rebooked':sum(x['eventual']=='rebooked_fulfilled' for x in cc),'consult_eventual_unserved':sum(x['eventual'] not in ('fulfilled','rebooked_fulfilled') for x in cc),'max_wait_days':max((x['wait_days'] for x in cc if x['wait_days']!=''),default=0),'service_staff_gap_min':sum(x['service_staff_gap_min'] for x in dd),'freight_trips':len(vv),'max_order_queue':max(x['order_queue'] for x in dd)}
 result['yearly']=[{'year':y,'meals':sum(x['meal_planned_ok'] for x in dd if x['year']==y),'cereal_ok':sum(x['cereal_ration_ok'] for x in dd if x['year']==y),'ride_rejected':sum(x['ride_blocked'] for x in dd if x['year']==y),'final_order_queue':[x for x in dd if x['year']==y][-1]['order_queue'],'final_cereal_stock_g':[x for x in dd if x['year']==y][-1]['depot_cereal_g'],'final_water_l':[x for x in dd if x['year']==y][-1]['tank_l'],'final_battery_wh':[x for x in dd if x['year']==y][-1]['cabinet_wh']} for y in sorted(set(x['year'] for x in dd))]
 return result
def run():
 original=old['scenario_inputs']['H13_ENERGY_BUFFER']
 original={**original,'staff_absent':{int(k):v for k,v in original['staff_absent'].items()}}
 cover={'clinical_strategy':'cover','clinic_cover_qualified':True,'clinic_cover_release':True,'clinic_cover_travel_right':True}
 rebook={'clinical_strategy':'rebook','clinic_rebook_consent':True}
 cfgs={'H13_BASE_56':original,
 'UNQUALIFIED_56':{**original,**cover,'clinic_cover_qualified':False},
 'NO_RELEASE_56':{**original,**cover,'clinic_cover_release':False},
 'NO_TRAVEL_PERMISSION_56':{**original,**cover,'clinic_cover_travel_right':False},
 'COVER_56':{**original,**cover},
 'REBOOK_NO_CONSENT_56':{**original,**rebook,'clinic_rebook_consent':False},
 'REBOOK_56':{**original,**rebook},
 'BASE_112':repeat_cfg(original),
 'COVER_112':repeat_cfg({**original,**cover}),
 'REBOOK_112':repeat_cfg({**original,**rebook}),
 'COVER_168':repeat_cfg({**original,**cover},3),
 }
 # A cross-year event adds disruption days 54-58 with no automatic entitlement to cargo or passengers.
 crossed=repeat_cfg({**original,**rebook})
 for k in ('road_days','ride_days','water_days','power_days'):
  crossed[k]=sorted(set(crossed.get(k,[])+list(range(54,59))))
 crossed['staff_absent'].update({55:['D-CLINIC'],56:['D-CLINIC']})
 cfgs['BOUNDARY_DISASTER_NO_RIGHTS_112']=crossed
 cfgs['BOUNDARY_DISASTER_RIGHTS_112']={**crossed,'backup_cargo_days':sorted(set(crossed.get('backup_cargo_days',[])+list(range(54,59)))),'backup_ride_days':sorted(set(crossed.get('backup_ride_days',[])+list(range(54,59))))}
 cfgs['BOUNDARY_RIGHTS_CEREAL_RETRY_112']={**cfgs['BOUNDARY_DISASTER_RIGHTS_112'],'daily_backup_freight_slots':2,'retry_cereal_order':True,'cereal_demand_driven':True}
 newfood=W/'w137-food/daily.csv.gz';new_map=[];regional_cases=[]
 if not newfood.exists():newfood=W/'w137-food/daily.csv'
 if newfood.exists():
  rrows=[r for r in C(newfood) if r['country_id']=='P147' and int(r['day'])<=112]
  for sc in sorted({r['scenario'] for r in rrows}):
   rs=sorted([r for r in rrows if r['scenario']==sc],key=lambda r:int(r['day']))
   assert len(rs)==112 and [int(r['day']) for r in rs]==list(range(1,113))
   inputs=[]
   for r in rs:
    d=int(r['day'])-1
    gi=(float(r['cereal_harvest_t'])+float(r['cereal_import_t']))/float(r['cereal_demand_t'])
    gf=min(1,max(0,float(r['cereal_consumed_t'])/float(r['cereal_demand_t'])))
    wf=min(1,max(0,float(r['gross_household_water_served_m3'])/float(r['gross_household_water_demand_m3'])))
    total=max(0,float(r['local_capture_m3'])+float(r['external_water_m3']))
    road_fraction=min(1,max(0,float(r['external_water_m3'])/total)) if total>0 and float(r['water_trucks'])>0 else 0
    g=max(0,round(3200*gf) if abs(gf-1)<1e-7 else math.floor(3200*gf));w=max(0,round(200*wf) if abs(wf-1)<1e-7 else math.floor(200*wf));rl=math.floor(w*road_fraction+1e-7);pl=w-rl
    inputs.append((g,pl,rl))
    new_map.append(dict(regional_scenario=sc,world_day=d,world_year=int(r['world_year']),season=r['season'],grain_input_fraction=gi,grain_served_fraction=gf,regional_grain_stock_end_t=r['grain_end_t'],regional_crop_event=r['crop_event'],gross_life_water_served_fraction=wf,water_road_share_hypothesis=road_fraction,district_grain_input_g=g,district_pipe_water_l=pl,district_road_water_l=rl,regional_food_trucks=r['food_trucks'],regional_water_trucks=r['water_trucks'],regional_route_slots=r['route_slots'],actual_capacity=None))
   gate=[int(r['day'])-1 for r in rs if int(float(r['route_slots']))==0]
   c=repeat_cfg({**original,**rebook})
   c.update(quotas=[(384,0)]*8,cereal_caps_g=[0]*8,road_water_caps_l=[0]*8,physical_daily_inputs=inputs,road_days=gate,ride_days=gate,backup_cargo_days=[],backup_ride_days=[],cereal_demand_driven=True,retry_cereal_order=True,daily_primary_freight_slots=3)
   cfgs['REGION_'+sc]=c;regional_cases.append(sc)
   if 'RESERVE' in sc:
    cfgs['REGION_'+sc+'_RIGHTS']={**c,'backup_cargo_days':gate,'backup_ride_days':gate,'daily_backup_freight_slots':2}
 logs=[];days_all=[];res=[];fac=[];veh=[];cases=[];cevents=[];staff=[];summ=[]
 for n,c in cfgs.items():
  ll,dd,ss,rr,ff,vv,cc,ce,st=execute(n,c)
  logs+=ll;days_all+=dd;res+=rr;fac+=ff;veh+=vv;cases+=cc;cevents+=ce;staff+=st
  summ.append(summarize_all(n,ll,dd,ss,rr,ff,vv,cc,ce,st))
 q={s['scenario']:s for s in summ};checks={}
 def ck(k,v):checks[k]=bool(v);assert v,k
 prior=next(s for s in old['summary'] if s['scenario']=='H13_ENERGY_BUFFER')
 ck('W136_28_conditions_unchanged',len(old['summary'])==28 and all(old['checks'].values()))
 ck('W136_H13_exact_baseline_reproduced',all(q['H13_BASE_56'][k]==prior[k] for k in ('planned_meal_ok','cereal_ration_ok','ride_blocked','facility_closed_days','direct_water_blocked_l','direct_energy_blocked_wh')) and q['H13_BASE_56']['consult_original_failed']==2)
 ck('daily_regional_exact_source_count',not regional_cases or len(new_map)==112*len(regional_cases))
 ck('daily_source_release_not_early',all(int(x['source'].split(':')[-1])==x['day'] for x in logs if x['action']=='daily-regional-input-release'))
 ck('new_regional_vehicle_slots',all(float(x['regional_food_trucks'])+float(x['regional_water_trucks'])<=float(x['regional_route_slots']) for x in new_map))
 ck('all_original_reservation_ids_unique',len(res)==sum(x['days'] for x in summ)*41 and len({(x['scenario'],x['reservation_id']) for x in res})==len(res))
 ck('exact_8_ids',{r['actor'] for r in res}=={x['id'] for x in f['people']})
 ck('intervals_no_kai_overlap',all(all(a['end']<=b['start'] for a,b in zip(sorted([r for r in staff if r['scenario']==n and r['day']==d and r['actor']=='liv:w131-kai'],key=lambda r:r['start']),sorted([r for r in staff if r['scenario']==n and r['day']==d and r['actor']=='liv:w131-kai'],key=lambda r:r['start'])[1:])) for n in cfgs for d in range(cfgs[n].get('horizon',56))))
 ck('credential_negative',q['UNQUALIFIED_56']['consult_original_failed']==2)
 ck('schedule_release_negative',q['NO_RELEASE_56']['consult_original_failed']==2)
 ck('travel_permission_negative',q['NO_TRAVEL_PERMISSION_56']['consult_original_failed']==2)
 ck('consent_negative',q['REBOOK_NO_CONSENT_56']['consult_eventual_unserved']==2)
 ck('authorized_cover_succeeds_with_cost',q['COVER_56']['consult_original_failed']==0 and q['COVER_56']['service_staff_gap_min']>0 and q['COVER_56']['facility_closed_days']==2)
 ck('rebook_no_overwrite',q['REBOOK_56']['consult_original_failed']==2 and q['REBOOK_56']['consult_rebooked']==2 and q['REBOOK_56']['consult_eventual_unserved']==0 and q['REBOOK_56']['max_wait_days']==2)
 ck('rebook_attendance_uses_real_water',sum(x['quantity'] for x in logs if x['scenario']=='REBOOK_56' and x['action']=='consult_rebook_water' and x['status']=='ok')==10)
 ck('three_world_years',q['COVER_168']['days']==168)
 ck('resource_and_lot_conserved',all(all(s['initial'][u]==s['end'][u]+s['consumed'].get(u,0) for u in s['initial']) for s in summ))
 ck('vehicle_slots_and_unique_ids',all(r['freight_trips']<=r['freight_slots'] for r in days_all) and len({r['vehicle_id'] for r in veh})==len(veh))
 ck('no_year_or_season_reset',all(all(curr['opening_'+k]==prev[k] for k in ('depot_meals','tank_l','cabinet_wh','home_raw','home_ready','home_packed','depot_cereal_g','external_cereal_g','external_meals','pipe_water_remaining_l','tanker_water_remaining_l')) and curr['opening_queue_ids']==prev['pending_order_ids'] and curr['opening_cereal_ids']==prev['pending_cereal_ids'] for n in cfgs for prev,curr in zip([d for d in days_all if d['scenario']==n],[d for d in days_all if d['scenario']==n][1:]) if curr['day']%14==0))
 ck('cross_year_disaster_permission_effect',q['BOUNDARY_DISASTER_RIGHTS_112']['ride_blocked']<q['BOUNDARY_DISASTER_NO_RIGHTS_112']['ride_blocked'])
 ck('cereal_retry_permission_improves_boundary',q['BOUNDARY_RIGHTS_CEREAL_RETRY_112']['cereal_ration_ok']>=q['BOUNDARY_DISASTER_RIGHTS_112']['cereal_ration_ok'])
 ck('all_original_3_rejections_preserved',sum(r['status']=='original_blocked' for r in res)==3*sum(s['days'] for s in summ))
 ck('cover_extra_power_finite',sum(x['quantity'] for x in logs if x['scenario']=='COVER_56' and x['action']=='clinic_cover_power' and x['status']=='ok')==120)
 ck('reschedule_distinct_dated_slots',len({(c['scenario'],c['actual_service_day'],c['actual_service_min']) for c in cases if c['eventual']=='rebooked_fulfilled'})==sum(c['eventual']=='rebooked_fulfilled' for c in cases))
 def save(n,rows,compress=False):
  b=io.StringIO(newline='');w=csv.DictWriter(b,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows);data=b.getvalue().encode()
  if compress:
   with open(P/n,'wb') as fp:
    with gzip.GzipFile(filename='',fileobj=fp,mode='wb',mtime=0) as gz:gz.write(data)
  else:(P/n).write_bytes(data)
 if new_map:save('regional-daily-mapping.csv',new_map)
 save('daily.csv',days_all);save('vehicles.csv',veh);save('ledger.csv.gz',logs,True);save('reservations.csv.gz',res,True);save('facilities.csv',fac);save('clinical-cases.csv',cases);save('clinical-events.csv',cevents);save('staff-intervals.csv',staff)
 out={'scope':'synthetic multi-year logistics and consultation capacity comparison; no verified clinical credential/road/region/runtime','source_sha256':{str(p.name):hashlib.sha256(p.read_bytes()).hexdigest() for p in ((old_path,old_result,newfood) if regional_cases else (old_path,old_result))},'fixed_refs':source,'scenario_inputs':cfgs,'checks':checks,'summary':summ,'actual_capacity':None,'actual_district_country_id':None,'new_region_scenarios':regional_cases,'new_daily_source_mapping':'daily regional cereal consumed/demand (including reserve withdrawal) times 3200g district synthetic load. Crop harvest+imports/demand chronology separately recorded, not availability. Water uses gross household served/demand times 200L (not agriculture capture), transport-mode split proxy external share among gross local+external when water trucks>0. Regional supply date preserved; no allocation to real district.'}
 (P/'results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
 for s in summ:print(s['scenario'],s['days'],s['planned_meal_ok'],s['cereal_ration_ok'],s['ride_blocked'],s['consult_original_failed'],s['consult_rebooked'],s['consult_eventual_unserved'],s['service_staff_gap_min'])
 print('checks',len(checks))
if __name__=='__main__':run()
