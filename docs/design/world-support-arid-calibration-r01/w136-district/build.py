import csv,json,hashlib,collections,importlib.util,gzip,io,math
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent
def C(p):return list(csv.DictReader(open(p)))
def J(p):return json.load(open(p))
old_path=W/'w135-district/build.py'
if not old_path.exists():old_path=next(W.parent.glob('*/w135-district/build.py'))
old_result=old_path.parent/'results.json'
spec=importlib.util.spec_from_file_location('w135baseline',old_path);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
f=base.f;events=base.events;source=base.source;old=J(old_result)
HORIZON=56
FOOD_MASS_UNITS=('meal','raw','ready','packed','drink','cereal_g')
nodes=['D-HOME','D-STORE','D-CLINIC','D-WORK','D-SCHOOL','D-SERVICE']
# rates/capacity entirely artificial. Base 3 planned home meals ready + 2 packed.
def execute(name,cfg):
 reserve=cfg.get('reserve',False);quarters=cfg['quotas'];assert len(quarters)==4;assert all(m>=0 and w>=0 for m,w in quarters);stock=collections.defaultdict(int);lots={};log=[];daily=[];queue=[];orders=set();sinks=collections.Counter();initial=collections.Counter();lot_initial=collections.Counter();lot_sinks=collections.Counter();reservations={};facility_records=[];vehicle_records=[];pending_cereal=[];cereal_orders=set();service_recovery=[]
 caps={('DEPOT','meal'):cfg.get('depot_meal_cap',192),('D-STORE','meal'):48,('D-HOME','raw'):30,('D-HOME','ready'):30,('D-HOME','packed'):12,('D-SERVICE','meal'):48,('DEPOT','drink'):cfg.get('depot_drink_cap',96),('D-STORE','drink'):24,('D-HOME','drink'):24,('TANK','water'):cfg.get('water_tank_cap_l',600 if reserve else 220),('CABINET','power'):cfg.get('cabinet_cap_wh',7500 if reserve else 2500)}
 for n in nodes:
  caps[n,'water']=40 if n=='D-HOME' else 20
  caps[n,'power']=1000
 def init(n,u,q):
  stock[n,u]+=q;initial[u]+=q
  if u in FOOD_MASS_UNITS and q:
   lots[n,u]=[(f'init:{n}:{u}',q)];lot_initial[f'init:{n}:{u}']+=q
 for ss,(meal,water) in enumerate(quarters):
  init(f'FUTURE:{ss}','meal',meal);init(f'FUTURE:{ss}','drink',cfg.get('quarter_drink_caps',[54]*4)[ss]);init(f'FUTURE:{ss}','water',water)
 road_water_caps=cfg.get('road_water_caps_l');
 if road_water_caps is not None:
  assert len(road_water_caps)==4 and all(isinstance(q,int) and q>=0 for q in road_water_caps)
  for ss,q in enumerate(road_water_caps):init(f'FUTURE_ROAD:{ss}','water',q)
 cereal_caps=cfg.get('cereal_caps_g');
 if cereal_caps is not None:
  assert len(cereal_caps)==4 and all(isinstance(q,int) and q>=0 for q in cereal_caps)
  for ss,q in enumerate(cereal_caps):init(f'FUTURE:{ss}','cereal_g',q)
  caps['DEPOT','cereal_g']=cfg.get('cereal_depot_capacity_g',44800)
  init('DEPOT','cereal_g',cfg.get('initial_cereal_g',0))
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
  opening_queue=';'.join(o[0] for o in queue)
  season=day//14+1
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
  facility_open={n:True for n in nodes}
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
   oid=f'order:{day}';assert oid not in orders;orders.add(oid);batch=cfg.get('spring_order_batch',48) if day<14 else 48;drinkbatch=cfg.get('spring_drink_batch',6) if day<14 else 6;queue.append((oid,day,batch,drinkbatch))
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
    cid=f'cereal-order:{day}';assert cid not in cereal_orders;cereal_orders.add(cid);pending_cereal.append((cid,day,cfg.get('cereal_delivery_batch_g',6400)))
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
    record(day,t,'facility-shift',n,n,'power',0,'ok' if facility_open[n] else 'blocked',reason=reservations[rid]['reason'],actor=p)
    continue
   if a in ('school','consult','purchase','ride') and not facility_open.get(n,True):
    reservations[rid].update(status='blocked',reason='facility_closed')
    record(day,t,'service-request',n,n,'meal',0,'blocked',reason='facility_closed',actor=p)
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
   elif a=='consult':ok=supply(day,t,n,'water',5,'consult',p);reservations[rid].update(status='fulfilled' if ok else 'blocked',reason='consult_water')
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
  for n in nodes:facility_records.append(dict(scenario=name,day=day,facility=n,operational_candidate=facility_open[n],staff_absence_injected=n in staff_absent,actual_capacity=None))
  assert len(reservations)==(day+1)*41

  for u in start:assert start[u]==end[u]+sinks[u],(name,day,u,start[u],end[u],sinks[u])
  dl=log[d0:];log[d0:]=sorted(dl,key=lambda x:x['minute']);daily.append(dict(scenario=name,day=day,season=season,freight_slots=slots,freight_trips=freight_used,meal_trips=slots_used['meal'],cereal_trips=slots_used['cereal'],water_trips=slots_used['water'],backup_ride_ok=backup_ride_used,pending_cereal_orders=len(pending_cereal),cereal_ration_ok=sum(x['status']=='ok' for x in dl if x['action']=='cereal-ration-proxy'),cereal_g_blocked=sum(x['quantity'] for x in dl if x['action']=='cereal-ration-proxy' and x['status']=='blocked'),depot_cereal_g=stock['DEPOT','cereal_g'],external_cereal_g=stock['EXTERNAL','cereal_g'],external_meals=stock['EXTERNAL','meal'],pipe_water_remaining_l=stock['PIPE','water'],tanker_water_remaining_l=stock['TANKER_SOURCE','water'],store_meals=stock['D-STORE','meal'],home_raw=stock['D-HOME','raw'],home_ready=stock['D-HOME','ready'],home_packed=stock['D-HOME','packed'],facility_closed=sum(not v for v in facility_open.values()),ride_blocked=sum(r['status']=='blocked' and r['action']=='ride' and r['day']==day for r in reservations.values()),reservation_records=len(reservations),meal_planned_ok=sum(x['status']=='ok' for x in dl if x['action'] in ('planned-meal','planned-packed')),planned_meal_blocked=sum(x['status']=='blocked' for x in dl if x['action'] in ('planned-meal','planned-packed')),supplemental_ok=int(any(x['action']=='supplemental-meal-budget-not-actor' and x['status']=='ok' for x in dl)),water_blocked=sum(x['quantity'] for x in dl if x['unit']=='water' and x['destination']=='CONSUMED' and x['status']=='blocked'),power_blocked=sum(x['quantity'] for x in dl if x['unit']=='power' and x['destination']=='CONSUMED' and x['status']=='blocked'),depot_meals=stock['DEPOT','meal'],tank_l=stock['TANK','water'],cabinet_wh=stock['CABINET','power'],order_queue=len(queue),pending_meals=sum(o[2] for o in queue),pending_order_ids=';'.join(o[0] for o in queue),oldest_order_age_days=(day-queue[0][1]) if queue else 0,opening_queue_ids=opening_queue,**{'opening_'+k:v for k,v in opening.items()}))
 return log,daily,dict(scenario=name,initial=dict(start),end=dict(totals()),consumed=dict(sinks),unfulfilled_orders=[dict(id=o[0],requested_day=o[1],meal=o[2],drink=o[3]) for o in queue],actual_capacity=None,pending_cereal_orders=[dict(id=o[0],requested_day=o[1],grams=o[2]) for o in pending_cereal],service_recoveries=service_recovery),list(reservations.values()),facility_records,vehicle_records
def summarize(n,ll,dd,ss,rr,ff,vv):
 return {**ss,'planned_meal_ok':sum(x['meal_planned_ok'] for x in dd),'planned_meal_blocked':sum(x['planned_meal_blocked'] for x in dd),'cereal_ration_ok':sum(x['cereal_ration_ok'] for x in dd),'cereal_unmet_g':sum(x['cereal_g_blocked'] for x in dd),'supplemental_ok_days':sum(x['supplemental_ok'] for x in dd),'direct_water_blocked_l':sum(x['water_blocked'] for x in dd),'direct_energy_blocked_wh':sum(x['power_blocked'] for x in dd),'ride_blocked':sum(x['ride_blocked'] for x in dd),'backup_ride_ok':sum(x['backup_ride_ok'] for x in dd),'facility_closed_days':sum(x['facility_closed'] for x in dd),'freight_trips':len(vv),'maximum_queue':max(x['order_queue'] for x in dd),'cereal_queue_final':dd[-1]['pending_cereal_orders']}
def run():
 oldcfg=old['scenarios']['PHYSICAL_H_LOCAL_RESERVE']
 close=list(range(14,28))
 # Existing H physical source transfer comes from W135 regional input/demand; general meal equivalents deliberately separate.
 extra_food={'quotas':[(768,oldcfg['quotas'][0][1])]+oldcfg['quotas'][1:],'spring_order_batch':96,'spring_drink_batch':12,'quarter_drink_caps':[108,54,54,54],'depot_meal_cap':512}
 cargo={'backup_cargo_days':close,'daily_backup_freight_slots':1}
 riders={'backup_ride_days':close,'backup_ride_reservations_per_day':3}
 cfgs={
  'H0_BASE':{**oldcfg},
  'H1_WATER_SMALL':{**oldcfg,'water_tank_cap_l':220,'water_daily_pipe_cap_l':200},
  'H2_WATER_EXPAND':{**oldcfg,'water_tank_cap_l':4000,'water_daily_pipe_cap_l':500},
  'H3_MEALS_PRELOAD':{**oldcfg,**extra_food},
  'H4_CARGO_DETOUR':{**oldcfg,**cargo},
  'H5_RIDER_DETOUR':{**oldcfg,**riders},
  'H6_BOTH_DETOURS':{**oldcfg,**cargo,**riders},
  'H7_PRELOAD_DETOUR':{**oldcfg,**extra_food,**cargo,**riders},
  'H8_SHARED_SLOT':{**oldcfg,'daily_primary_freight_slots':1,'retry_cereal_order':True},
  'H9_WATER_TANKER':{**oldcfg,'water_tanker_mode':True,'daily_primary_freight_slots':2,'retry_cereal_order':True},
  'H10_SHARED_ONLY':{**oldcfg,'water_tanker_mode':True,'daily_primary_freight_slots':1,'retry_cereal_order':True},
  'H11_MULTI_SLOT':{**oldcfg,'water_tanker_mode':True,'daily_primary_freight_slots':3,'retry_cereal_order':True},
  'H12_GRID_STAFF':{**oldcfg,**cargo,**riders,'power_days':list(range(14,18)),'water_days':list(range(14,18)),'staff_absent':{15:['D-CLINIC'],16:['D-CLINIC']}},
  'H13_ENERGY_BUFFER':{**oldcfg,**cargo,**riders,'power_days':list(range(14,18)),'water_days':list(range(14,18)),'staff_absent':{15:['D-CLINIC'],16:['D-CLINIC']},'cabinet_cap_wh':12000},
 }
 # New W136 regional mass inputs appended below, as they are not interchangeable with old meal units.
 source_mapping=[]
 newfood=W/'w136-food/seasonal.csv'
 assert newfood.exists(),newfood
 ssrows=[r for r in C(newfood) if r['country_id']=='P147']
 selected=['L_OLD','P_ONLY','J_JOINT','K_LIMITED_DONOR','M_NO_RIGHTS','N_SHARED_ROAD','O_RESERVE_CLOSURE','Q_LITERAL_CROP','R_LOCAL25','S_LOSS_LOW_EFF','T_NO_RAIN_CREDIT','U_NO_RAIN_LIMITED']
 def floor_nominal(d,r):return round(d*r) if abs(r-1)<1e-7 else math.floor(d*r)
 for code in selected:
  rs=[r for r in ssrows if r['scenario']==code]
  assert len(rs)==4 and [r['season'] for r in rs]==['N_spring','N_summer','N_autumn','N_winter']
  cc=[];pw=[];rw=[]
  for r in rs:
   gr=(float(r['harvest_t'])+float(r['cereal_import_t']))/float(r['cereal_demand_t'])
   pp=(float(r['local_gross_water_m3'])+float(r['external_pipe_water_m3']))/float(r['gross_life_water_demand_m3'])
   rp=float(r['external_road_water_m3'])/float(r['gross_life_water_demand_m3'])
   g=floor_nominal(44800,gr);w=floor_nominal(2800,pp);t=floor_nominal(2800,rp)
   cc.append(g);pw.append(w);rw.append(t)
   source_mapping.append({'regional_scenario':code,'season':r['season'],'hydro_source':r['hydro_source'],'regional_grain_input_fraction':gr,'regional_pipe_plus_local_water_fraction':pp,'regional_road_water_fraction':rp,'district_grain_g':g,'district_pipe_plus_local_water_l':w,'district_tanker_water_l':t,'regional_food_trucks':r['integer_food_trucks'],'regional_water_trucks':r['integer_water_trucks'],'regional_available_slots':r['available_vehicle_slots'],'local_vehicle_slots':'artificial_2_or_3_daily_not_regional_share','actual_capacity':None})
  c={**oldcfg,'quotas':list(zip([384]*4,pw)),'cereal_caps_g':cc,'road_water_caps_l':rw,'road_days':close if code=='O_RESERVE_CLOSURE' else [],'ride_days':close if code=='O_RESERVE_CLOSURE' else [],'daily_primary_freight_slots':2}
  cfgs['REGIONAL_'+code]=c
  if code=='O_RESERVE_CLOSURE':cfgs['REGIONAL_O_PLUS_DETOURS']={**c,**cargo,**riders}
  if code=='N_SHARED_ROAD':cfgs['REGIONAL_N_3_SLOTS']={**c,'daily_primary_freight_slots':3}

 logs=[];days=[];summaries=[];res=[];fac=[];vehicles=[]
 for n,cfg in cfgs.items():
  ll,dd,ss,rr,ff,vv=execute(n,cfg);logs+=ll;days+=dd;res+=rr;fac+=ff;vehicles+=vv
  summaries.append(summarize(n,ll,dd,ss,rr,ff,vv))
 checks={}
 def ck(k,v):checks[k]=bool(v);assert v,k
 q={s['scenario']:s for s in summaries}
 prior=next(s for s in old['summary'] if s['scenario']=='PHYSICAL_H_LOCAL_RESERVE')
 ck('w135_13_conditions_unchanged',len(old['scenarios'])==13 and all(old['checks'].values()))
 ck('W135_reference_reproduced',q['H0_BASE']['planned_meal_ok']==prior['meals_ok']==395 and q['H0_BASE']['ride_blocked']==prior['rides_blocked']==42 and q['H0_BASE']['cereal_ration_ok']==prior['cereal_ration_ok']==448 and q['H0_BASE']['direct_water_blocked_l']==prior['direct_water_blocked_l']==0)
 ck('new_regional_48_rows',len(source_mapping)==48)
 ck('regional_integer_slot_ledger',all(float(r['regional_food_trucks']).is_integer() and float(r['regional_water_trucks']).is_integer() and float(r['regional_food_trucks'])+float(r['regional_water_trucks'])<=float(r['regional_available_slots']) for r in source_mapping))
 ck('regional_modes_split_water',any(r['district_tanker_water_l']>0 for r in source_mapping) and any(r['district_pipe_plus_local_water_l']>0 for r in source_mapping))
 ck('regional_no_rights_negative',q['REGIONAL_M_NO_RIGHTS']['cereal_unmet_g']>0 and q['REGIONAL_M_NO_RIGHTS']['direct_water_blocked_l']>0)
 ck('56_days_all_cases',len(days)==len(cfgs)*56)
 ck('same_41_original_plan_refs',len(res)==len(cfgs)*56*41 and len({(r['scenario'],r['reservation_id']) for r in res})==len(res))
 ck('same_8_ids',{r['actor'] for r in res}=={x['id'] for x in f['people']})
 ck('all_resource_conservation',all(all(s['initial'][u]==s['end'][u]+s['consumed'].get(u,0) for u in s['initial']) for s in summaries))
 ck('integer_trip_capacity',all(isinstance(v['quantity'],int) and v['quantity']<=v['capacity'] for v in vehicles) and all(x['freight_trips']<=x['freight_slots'] for x in days))
 ck('vehicle_ids_unique',len({v['vehicle_id'] for v in vehicles})==len(vehicles))
 ck('all_closures_candidate',all(v['route']!='primary' for v in vehicles if v['day'] in cfgs[v['scenario']].get('road_days',[])))
 ck('water_small_negative',q['H1_WATER_SMALL']['direct_water_blocked_l']>0)
 ck('water_expansion_no_residual_food_fix',q['H2_WATER_EXPAND']['planned_meal_ok']==q['H0_BASE']['planned_meal_ok'])
 ck('meal_preload_effect',q['H3_MEALS_PRELOAD']['planned_meal_ok']>q['H0_BASE']['planned_meal_ok'])
 ck('ride_alternate_restores_reservations',q['H5_RIDER_DETOUR']['ride_blocked']==0 and q['H5_RIDER_DETOUR']['backup_ride_ok']==42)
 ck('ride_alternate_does_not_manufacture_food',q['H5_RIDER_DETOUR']['planned_meal_ok']==q['H0_BASE']['planned_meal_ok'])
 ck('combined_road_constraints',q['H7_PRELOAD_DETOUR']['planned_meal_ok']==448 and q['H7_PRELOAD_DETOUR']['ride_blocked']==0)
 ck('shared_capacity_negative',q['H10_SHARED_ONLY']['cereal_unmet_g']>0 or q['H10_SHARED_ONLY']['direct_water_blocked_l']>0)
 ck('power_reserve_independent_effect',q['H13_ENERGY_BUFFER']['direct_energy_blocked_wh']<q['H12_GRID_STAFF']['direct_energy_blocked_wh'] and q['H13_ENERGY_BUFFER']['planned_meal_ok']>q['H12_GRID_STAFF']['planned_meal_ok'])
 ck('physical_staff_absence_not_solved_by_energy',q['H13_ENERGY_BUFFER']['facility_closed_days']==2 and sum(r['scenario']=='H13_ENERGY_BUFFER' and r['action']=='consult' and r['status']=='blocked' for r in res)==2)
 ck('no_stock_reset_at_season_boundary',all(all(curr['opening_'+k]==prev[k] for k in ('depot_meals','tank_l','cabinet_wh','home_raw','home_ready','home_packed','depot_cereal_g','external_cereal_g','external_meals','pipe_water_remaining_l','tanker_water_remaining_l')) and curr['opening_queue_ids']==prev['pending_order_ids'] for n in cfgs for prev,curr in zip([d for d in days if d['scenario']==n],[d for d in days if d['scenario']==n][1:]) if curr['day']%14==0))
 def save(n,rows,compress=False):
  b=io.StringIO(newline='');w=csv.DictWriter(b,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows);data=b.getvalue().encode()
  if compress:
   with open(P/n,'wb') as fp:
    with gzip.GzipFile(filename='',fileobj=fp,mode='wb',mtime=0) as gz:gz.write(data)
  else:(P/n).write_bytes(data)
 save('regional-mapping.csv',source_mapping);save('daily.csv',days);save('vehicles.csv',vehicles);save('ledger.csv.gz',logs,True);save('reservations.csv.gz',res,True);save('facilities.csv',fac)
 out={'scope':'conditional district sensitivity, not real transport engineering, full diet, regional allocation or game','source_sha256':{str(p.name):hashlib.sha256(p.read_bytes()).hexdigest() for p in (old_path,old_result,newfood)},'old_13_conditions_preserved':True,'fixed_refs':source,'scenario_inputs':cfgs,'checks':checks,'summary':summaries,'actual_capacity':None,'actual_district_country_id':None}
 (P/'results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
 for s in summaries:print(s['scenario'],s['planned_meal_ok'],s['cereal_ration_ok'],s['direct_water_blocked_l'],s['ride_blocked'],s['freight_trips'])
 print('checks',len(checks))
if __name__=='__main__':run()
