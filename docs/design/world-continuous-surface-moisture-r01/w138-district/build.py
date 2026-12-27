import csv,json,hashlib,collections,importlib.util,gzip,io,math
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent
def C(p):
 with (gzip.open(p,'rt') if str(p).endswith('.gz') else open(p)) as fp:return list(csv.DictReader(fp))
def J(p):return json.load(open(p))
old_path=W/'w137-district/build.py'
if not old_path.exists():old_path=next(W.parent.glob('*/w137-district/build.py'))
old_result=old_path.parent/'results.json'
spec=importlib.util.spec_from_file_location('w137baseline',old_path);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
f=base.f;events=base.events;source=base.source;old=J(old_result)
GROUPS=('protein_chilled_g','pulse_dry_g','veg_fresh_g','veg_preserved_g','fruit_fresh_g','fruit_preserved_g','oil_g')
CHILLED={'protein_chilled_g','veg_fresh_g','fruit_fresh_g'}
SHELF={'protein_chilled_g':3,'pulse_dry_g':28,'veg_fresh_g':5,'veg_preserved_g':28,'fruit_fresh_g':5,'fruit_preserved_g':28,'oil_g':28}
HORIZON=56
FOOD_MASS_UNITS=('meal','raw','ready','packed','drink','cereal_g')+GROUPS
nodes=['D-HOME','D-STORE','D-CLINIC','D-WORK','D-SCHOOL','D-SERVICE']
# rates/capacity entirely artificial. Base 3 planned home meals ready + 2 packed.
def execute(name,cfg):
 HORIZON=cfg.get('horizon',56);assert HORIZON%14==0;reserve=cfg.get('reserve',False);quarters=cfg['quotas'];assert len(quarters)==HORIZON//14;assert all(m>=0 and w>=0 for m,w in quarters);stock=collections.defaultdict(int);lots={};log=[];daily=[];queue=[];orders=set();sinks=collections.Counter();initial=collections.Counter();lot_initial=collections.Counter();lot_sinks=collections.Counter();reservations={};facility_records=[];vehicle_records=[];pending_cereal=[];cereal_orders=set();service_recovery=[];clinical_cases={};clinical_events=[];staff_intervals=[];clinical_pending=[];meal_records=[];cold_records=[];meal_expiry=[];meal_plan=[]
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
 food_mode=cfg.get('food_mode',False)
 if food_mode:
  # Additional groups are explicit independent finite synthetic quotas, NOT sourced from regional cereal totals.
  input_g=cfg['grocery_daily_g'];physical_grocery=cfg.get('physical_grocery_daily')
  assert all(isinstance(input_g.get(g,0),int) and input_g.get(g,0)>=0 for g in GROUPS)
  for d in range(HORIZON):
   for g in GROUPS:init(f'FOOD_FUTURE:{d}',g,(physical_grocery[d].get(g,input_g.get(g,0)) if physical_grocery else input_g.get(g,0))+(cfg.get('grocery_first_day_extra_g',{}).get(g,0) if d==0 else 0))
  for n in ('DEPOT','D-HOME','D-SERVICE'):
   for g in GROUPS:caps[n,g]=cfg.get('grocery_group_cap_g',18000) if n!='D-HOME' else 6000
  caps['D-HOME','cereal_g']=12000;caps['D-SERVICE','cereal_g']=40000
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
  if unit(u) in ('meal_equiv','drink','cereal_g')+GROUPS:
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
  if unit(u) in ('meal_equiv','drink','cereal_g')+GROUPS:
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
   if unit(u) in ('meal_equiv','drink','cereal_g')+GROUPS:assert q==sum(k for _,k in lots.get((n,u),[]))
   v[unit(u)]+=q
  for entries in lots.values():
   for lid,n in entries:lot_current[lid]+=n
  assert lot_initial==lot_current+lot_sinks,(name,lot_initial,lot_current,lot_sinks)
  return v
 start=totals()
 for day in range(HORIZON):
  d0=len(log);m0=len(meal_records)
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
  slots_used={'meal':0,'cereal':0,'water':0,'grocery':0}
  def vehicle(kind,cargo,qty,capacity,minute):
   nonlocal freight_used
   assert freight_used<slots and isinstance(qty,int) and qty>=0 and qty<=capacity
   path='primary' if freight_used<primary_slots else 'backup';freight_used+=1;slots_used[kind]+=1
   vehicle_records.append(dict(scenario=name,day=day,minute=minute,vehicle_id=f'{name}:{day}:{freight_used}',route=path,kind=kind,unit=cargo,quantity=qty,capacity=capacity,actual_capacity=None))

  # dispatch fixed finite source orders every other day; FIFO delay, only one truck per morning.
  if not food_mode and day%2==0:
   oid=f'order:{day}';assert oid not in orders;orders.add(oid);batch=cfg.get('spring_order_batch',48) if day%56<14 else 48;drinkbatch=cfg.get('spring_drink_batch',6) if day%56<14 else 6;queue.append((oid,day,batch,drinkbatch))
  if not food_mode and queue:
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

   if not food_mode:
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
  if food_mode:
   # Date-dependent synthetic food lots are released once, on their specified day.
   for g in GROUPS:
    if stock[f'FOOD_FUTURE:{day}',g]:move(day,311,'daily-grocery-release',f'FOOD_FUTURE:{day}','GROCERY-EXTERNAL',g,stock[f'FOOD_FUTURE:{day}',g])
   cold_ok={}
   for n in ('DEPOT','D-HOME','D-SERVICE'):
    # Shared finite cabinet, not independent free refrigeration.
    cold_ok[n]=day not in cfg.get('cold_forced_failure_days',[]) and supply(day,312,n,'power',cfg.get('cold_energy_wh',40),'food-refrigeration')
    cold_records.append(dict(scenario=name,day=day,node=n,cold_candidate_ok=cold_ok[n],forced_failure=day in cfg.get('cold_forced_failure_days',[]),actual_temperature=None))
   # Lot expiry dates are artificial conditions, not food-safety recommendations.
   for n in ('GROCERY-EXTERNAL','DEPOT','D-HOME','D-SERVICE'):
    for g in GROUPS:
     aa=lots.get((n,g),[])
     while aa:
      lid,k=aa[0];birth=int(lid.split(':')[2]);expired=day-birth>=SHELF[g]
      cold_failed=n!='GROCERY-EXTERNAL' and g in CHILLED and not cold_ok[n]
      if not expired and not cold_failed:break
      move(day,313,'grocery-quarantine-cold' if cold_failed else 'grocery-expiry',n,'GROCERY-WASTE',g,k)
   # Dedicated combined grocery shipment consumes one of the SAME integer freight slots.
   # Upstream refrigeration itself is a separate unverified boundary.
   if freight_used<slots:
    cap=cfg.get('grocery_payload_g',20000);sent=0
    for g in GROUPS:
     if g in CHILLED and not cold_ok['DEPOT']:continue
     q=min(stock['GROCERY-EXTERNAL',g],cap-sent,caps['DEPOT',g]-stock['DEPOT',g])
     if q>0:sent+=move(day,316,'grocery-delivery','GROCERY-EXTERNAL','DEPOT',g,q)
    if sent:vehicle('grocery','mixed_food_g',sent,cap,316)
   elif any(stock['GROCERY-EXTERNAL',g] for g in GROUPS):
    record(day,316,'grocery-delivery','GROCERY-EXTERNAL','DEPOT','oil_g',0,'blocked',reason='shared_integer_freight_slots')
   # Reserve finite daily portions by home (8 meals incl packed) and service (16).
   # No food is generated at kitchen; grade/geometry of receiving facility remains hypothetical.
   for n,g_goal in [('D-HOME',1070),('D-SERVICE',2130)]:
    q=min(g_goal,stock['DEPOT','cereal_g'],caps[n,'cereal_g']-stock[n,'cereal_g'])
    if q:move(day,318,'grain-local-allocation','DEPOT',n,'cereal_g',q)
   for g in GROUPS:
    unit_goal={'protein_chilled_g':50,'pulse_dry_g':20,'veg_fresh_g':80,'veg_preserved_g':80,'fruit_fresh_g':50,'fruit_preserved_g':50,'oil_g':9}[g]
    targets=[('D-HOME',8),('D-SERVICE',16)]
    if cfg.get('allocation_rotation',False) and day%2:targets.reverse()
    for n,cnt in targets:
     if g in CHILLED and not cold_ok[n]:continue
     other={'protein_chilled_g':'pulse_dry_g','pulse_dry_g':'protein_chilled_g','veg_fresh_g':'veg_preserved_g','veg_preserved_g':'veg_fresh_g','fruit_fresh_g':'fruit_preserved_g','fruit_preserved_g':'fruit_fresh_g'}.get(g)
     other_unit=50 if other=='protein_chilled_g' else 20 if other=='pulse_dry_g' else unit_goal
     already_other=(stock[n,other]//other_unit)*unit_goal if other else 0
     target=67 if g=='oil_g' and n=='D-HOME' else 133 if g=='oil_g' else cnt*unit_goal
     q=min(max(0,target-stock[n,g]-already_other),stock['DEPOT',g],caps[n,g]-stock[n,g])
     if q:move(day,319,'grocery-local-allocation','DEPOT',n,g,q)
   meals=[];prepared={}
   # Explicit 8 original household plans + 16 additional candidate individual meals.
   # Candidate worker lunch breaks are released explicitly, not costless simultaneous work.
   roster=[
    ('aya','D-HOME','D-WORK',720,'D-HOME',True),('mio','D-HOME','D-SCHOOL',675,'D-HOME',True),('ren','D-HOME','D-SERVICE',690,'D-SERVICE',False),
    ('sora','D-SERVICE','D-STORE',680,'D-SERVICE',False),('nagi','D-SERVICE','D-SCHOOL',685,'D-SERVICE',False),('emi','D-SERVICE','D-CLINIC',690,'D-SERVICE',False),('kai','D-SERVICE','D-SERVICE',695,'D-SERVICE',False),('tomo','D-SERVICE','D-SERVICE',700,'D-SERVICE',False)]
   for short,home,lp,lt,lk,packed in roster:
    pid='liv:w131-'+short
    meals.extend([dict(actor=pid,slot='breakfast',place=home,kitchen=home,prep=370,serve=390,grain=130,oil=8,original=short in ('aya','mio','ren'),break_permission=False),
      dict(actor=pid,slot='lunch',place=lp,kitchen=lk,prep=370,serve=lt,grain=130,oil=8,original=packed,break_permission=short in ('sora','nagi','emi','kai')),
      dict(actor=pid,slot='dinner',place=home,kitchen=home,prep=1095,serve=1125,grain=140,oil=9,original=short in ('aya','mio','ren'),break_permission=False)])
   food_actions=[]
   for m in meals:
    rid=f"{day}:{m['actor']}:{m['slot']}";m['meal_id']=rid
    m['status']='pending';m['reason']='';m['source_lots']='';m['grain_g']=0;m['protein_g']=0;m['vegetable_g']=0;m['fruit_g']=0;m['oil_g']=0
    m['substitutions']='';m['packed_holder']='';m['staff_break_min']=0;m['water_l']=0;m['energy_wh']=0
    meal_plan.append(dict(scenario=name,day=day,meal_id=rid,actor=m['actor'],slot=m['slot'],place=m['place'],kitchen=m['kitchen'],prep=m['prep'],serve=m['serve'],original=m['original']))
    # Rotation affects within-time prep preference, not clock or original plans.
    rank=(roster.index(next(x for x in roster if 'liv:w131-'+x[0]==m['actor']))-day)%8 if cfg.get('allocation_rotation',False) else roster.index(next(x for x in roster if 'liv:w131-'+x[0]==m['actor']))
    food_actions.extend([(m['prep'],0,rank,m),(m['serve'],2,rank,m)])
    if m['place']!=m['kitchen']:food_actions.append((440,1,rank,m))
   food_actions.sort(key=lambda x:(x[0],x[1],x[2],x[3]['slot']))
   food_index=0
   def food_advance(until):
    nonlocal food_index
    while food_index<len(food_actions) and food_actions[food_index][0]<=until:
     t,kind,rank,m=food_actions[food_index];food_index+=1;n=m['kitchen'];pid=m['actor'];rid=m['meal_id'];dst='PREPARED:'+rid
     if kind==0:
      opts=[('protein_chilled_g','pulse_dry_g',50,20),('veg_fresh_g','veg_preserved_g',80,80),('fruit_fresh_g','fruit_preserved_g',50,50)]
      chosen=[('cereal_g',m['grain']),('oil_g',m['oil'])];subs=[];missing=[]
      if stock[n,'cereal_g']<m['grain']:missing.append('grain')
      if stock[n,'oil_g']<m['oil']:missing.append('oil')
      for primary,alternate,gq,altq in opts:
       if cold_ok[n] and stock[n,primary]>=gq:chosen.append((primary,gq))
       elif cfg.get('allow_substitution',True) and stock[n,alternate]>=altq:chosen.append((alternate,altq));subs.append(primary+'->'+alternate)
       else:missing.append(primary)
      util=stock['TANK','water']+stock[n,'water']>=1 and stock['CABINET','power']+stock[n,'power']>=15
      if missing or not util:
       m.update(status='blocked',reason='missing_group:'+','.join(missing) if missing else 'cook_utility')
       record(day,t,'individual-meal-prep',n,dst,'oil_g',0,'blocked',reason=m['reason'],actor=pid);continue
      assert supply(day,t,n,'water',1,'individual-cook-water',pid);assert supply(day,t,n,'power',15,'individual-cook-energy',pid)
      for g,q in chosen:assert move(day,t,'individual-meal-prep',n,dst,g,q)==q
      prepared[rid]=chosen;m.update(status='prepared',substitutions=';'.join(subs),water_l=1,energy_wh=15)
     elif kind==1:
      if m['status']=='prepared':
       # Packed holder follows the fixed actor travel plan; no anonymous teleport/second meal.
       carry='PACKED:'+rid
       for g,q in prepared[rid]:assert move(day,t,'individual-packed-carry',dst,carry,g,q)==q
       m['packed_holder']=pid
     else:
      if m['status']=='prepared':
       if m['place']!=m['kitchen']:dst='PACKED:'+rid
       # Explicit packed holder and abstract transport route; serving time limits are test assumptions.
       expired=t-m['prep']>cfg.get('prepared_hold_limit_min',360)
       if m['break_permission']:
        shifts=[r for r in reservations.values() if r['day']==day and r['actor']==pid and r['action']=='shift' and r['place']==m['place']]
        allowed=cfg.get('worker_break_permission',True) and len(shifts)==1 and shifts[0]['status'] in ('fulfilled','partial_reassigned') and int(shifts[0]['start'])<=t and t+15<=int(shifts[0]['end'])
        if allowed:
         shifts[0]['reason']+=';meal_break_15min_candidate';m['staff_break_min']=15
       else:allowed=True
       if expired or not allowed:
        for g,q in prepared[rid]:move(day,t,'prepared-meal-waste',dst,'GROCERY-WASTE',g,q)
        m.update(status='blocked',reason='prepared_hold_limit' if expired else 'meal_break_permission_or_shift')
       else:
        # Individual meal is accepted only if every constituent lot transfers and is eaten.
        lotrefs=[]
        for g,q in prepared[rid]:
         lotrefs.extend(lid+'='+str(k) for lid,k in lots[dst,g])
         assert consume(day,t,dst,g,q,'individual-consume',pid)
        m.update(status='fulfilled',reason='all_recipe_groups',source_lots=';'.join(lotrefs),grain_g=m['grain'],protein_g=sum(q for g,q in prepared[rid] if g in ('protein_chilled_g','pulse_dry_g')),vegetable_g=80,fruit_g=50,oil_g=m['oil'])
      assert m['status'] in ('fulfilled','blocked')
      meal_records.append({'scenario':name,'day':day,**m})
  else:
   def food_advance(until):pass
  # Local replenishment bounded by explicit stock; route within same fixture not physical road proof.
  if not food_mode:move(day,320,'store-restock','DEPOT','D-STORE','meal',min(12,caps['D-STORE','meal']-stock['D-STORE','meal']),exact=False)
  if not food_mode:move(day,320,'store-restock','DEPOT','D-STORE','drink',min(6,caps['D-STORE','drink']-stock['D-STORE','drink']),exact=False)
  if not food_mode:move(day,321,'service-restock','DEPOT','D-SERVICE','meal',16,exact=False)
  supplemental=food_mode
  for e in sorted(events,key=lambda x:int(x['start_min'])):
   if not supplemental and int(e['start_min'])>=1095:
    if facility_open['D-SERVICE']:consume(day,1040,'D-SERVICE','meal',16,'supplemental-meal-budget-not-actor')
    else:record(day,1040,'supplemental-meal-budget-not-actor','D-SERVICE','CONSUMED','meal',16,'blocked',reason='facility_closed')
    if facility_open['D-STORE']:move(day,1050,'supplemental-household-allocation','D-STORE','D-HOME','meal',5,'raw')
    else:record(day,1050,'supplemental-household-allocation','D-STORE','D-HOME','meal',5,'blocked',reason='facility_closed')
    supplemental=True
   t=int(e['start_min']);a=e['action'];n=e['place_id'];p=e['actor_id'];food_advance(t)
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
   elif a=='meal':
    if food_mode:
     mr=next(x for x in meal_records[m0:] if x['actor']==p and x['serve']==t);ok=mr['status']=='fulfilled';reservations[rid].update(status='fulfilled' if ok else 'blocked',reason='physical_meal:'+mr['reason']);record(day,t,'planned-meal',n,n,'meal',0,'ok' if ok else 'blocked',reason=mr['meal_id'],actor=p)
    else:reservations[rid].update(status='fulfilled' if consume(day,t,'D-HOME','ready',1,'planned-meal',p) else 'blocked',reason='meal_resource')
   elif a=='lunch_packed':
    if food_mode:
     mr=next(x for x in meal_records[m0:] if x['actor']==p and x['serve']==t);ok=mr['status']=='fulfilled';reservations[rid].update(status='fulfilled' if ok else 'blocked',reason='physical_meal:'+mr['reason']);record(day,t,'planned-packed',n,n,'meal',0,'ok' if ok else 'blocked',reason=mr['meal_id'],actor=p)
    else:reservations[rid].update(status='fulfilled' if consume(day,t,'D-HOME','packed',1,'planned-packed',p) else 'blocked',reason='packed_resource')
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
    if food_mode:reservations[rid].update(status='observed',reason='original_purchase_not_reexecuted_candidate_food_route');continue
    # original 3 food +3 drinks from store, explicit delivery to home inventory at 17:00.
    if stock[n,'meal']>=3 and stock[n,'drink']>=3 and stock['D-HOME','raw']+3<=caps['D-HOME','raw'] and stock['D-HOME','drink']+3<=caps['D-HOME','drink']:
     # carry is explicit and regularized, not charging budget.
     reservations[rid].update(status='fulfilled',reason='purchase_resource');move(day,t,'purchase','D-STORE','CARRY','meal',3);move(day,t,'purchase','D-STORE','CARRY','drink',3)
     move(day,1020,'carry-home','CARRY','D-HOME','meal',3,'raw');move(day,1020,'carry-home','CARRY','D-HOME','drink',3)
    else:reservations[rid].update(status='blocked',reason='stock_or_capacity');record(day,t,'purchase',n,'D-HOME','meal',3,'blocked',reason='stock_or_capacity',actor=p)
   elif a=='cook':
    if food_mode:reservations[rid].update(status='observed',reason='physical_group_prep_record_separate')
    else:cook(day,t,3,[('ready',3)],'planned-cook',4,180);reservations[rid].update(status='fulfilled' if log[-1]['status']=='ok' else 'blocked',reason='cook_resource')
  # New aggregate provisioning is not a plan/action for the 8 IDs. Remaining 16 of nominal 24 meal units.
  food_advance(1440)
  assert supplemental
  if not food_mode:
   consume(day,1230,'D-HOME','drink',3,'household-drink-budget')
   cook(day,1290,5,[('ready',3),('packed',2)],'next-day-prep',10,300)
  # budget auxiliary service draws to bring more facilities into comparison, not physiological demand.
  for n,q in [('D-CLINIC',10),('D-WORK',15),('D-STORE',8),('D-SERVICE',16)]:supply(day,1300,n,'water',q,'aux-service')
  assert freight_used==len([v for v in vehicle_records if v['day']==day])<=slots
  # The ledger retains consumed lot identity; discard only empty temporary holders, never inventory.
  if food_mode:
   for k in list(stock):
    if stock[k]==0 and k[0].startswith(('PREPARED:','PACKED:')):stock.pop(k);lots.pop(k,None)
  end=totals()
  # At year/season boundary still no reset; staff intervals audited separately.
  spans=sorted([r for r in staff_intervals if r['day']==day and r['actor']=='liv:w131-kai'],key=lambda r:r['start']);assert all(a['end']<=b['start'] for a,b in zip(spans,spans[1:]))
  for n in nodes:facility_records.append(dict(scenario=name,day=day,facility=n,operational_candidate=facility_open[n],staff_absence_injected=n in staff_absent,actual_capacity=None))
  assert len(reservations)==(day+1)*41

  for u in start:assert start[u]==end[u]+sinks[u],(name,day,u,start[u],end[u],sinks[u])
  dl=log[d0:];log[d0:]=sorted(dl,key=lambda x:x['minute']);daily.append(dict(scenario=name,day=day,year=year,season=season,individual_meal_ok=sum(r['status']=='fulfilled' for r in meal_records[m0:]),individual_meal_blocked=sum(r['status']=='blocked' for r in meal_records[m0:]),individual_grain_consumed_g=sum(r['grain_g'] for r in meal_records[m0:]),substituted_meals=sum(r['status']=='fulfilled' and bool(r['substitutions']) for r in meal_records[m0:]),clinic_same_day_ok=sum(c['day']==day and c['initial']=='fulfilled' for c in clinical_cases.values()),clinic_rebooked_today=sum(c['eventual']=='rebooked_fulfilled' and c['actual_service_day']==day for c in clinical_cases.values()),clinic_pending=len(clinical_pending),service_staff_gap_min=service_gap,freight_slots=slots,freight_trips=freight_used,meal_trips=slots_used['meal'],cereal_trips=slots_used['cereal'],water_trips=slots_used['water'],backup_ride_ok=backup_ride_used,pending_cereal_orders=len(pending_cereal),pending_cereal_ids=';'.join(o[0]+':'+str(o[2]) for o in pending_cereal),opening_cereal_ids=opening_cereal_queue,cereal_ration_ok=sum(x['status']=='ok' for x in dl if x['action']=='cereal-ration-proxy'),cereal_g_blocked=sum(x['quantity'] for x in dl if x['action']=='cereal-ration-proxy' and x['status']=='blocked'),depot_cereal_g=stock['DEPOT','cereal_g'],external_cereal_g=stock['EXTERNAL','cereal_g'],external_meals=stock['EXTERNAL','meal'],pipe_water_remaining_l=stock['PIPE','water'],tanker_water_remaining_l=stock['TANKER_SOURCE','water'],store_meals=stock['D-STORE','meal'],home_raw=stock['D-HOME','raw'],home_ready=stock['D-HOME','ready'],home_packed=stock['D-HOME','packed'],facility_closed=sum(not v for v in facility_open.values()),ride_blocked=sum(r['status']=='blocked' and r['action']=='ride' and r['day']==day for r in reservations.values()),reservation_records=len(reservations),meal_planned_ok=sum(x['status']=='ok' for x in dl if x['action'] in ('planned-meal','planned-packed')),planned_meal_blocked=sum(x['status']=='blocked' for x in dl if x['action'] in ('planned-meal','planned-packed')),supplemental_ok=int(any(x['action']=='supplemental-meal-budget-not-actor' and x['status']=='ok' for x in dl)),water_blocked=sum(x['quantity'] for x in dl if x['unit']=='water' and x['destination']=='CONSUMED' and x['status']=='blocked'),power_blocked=sum(x['quantity'] for x in dl if x['unit']=='power' and x['destination']=='CONSUMED' and x['status']=='blocked'),depot_meals=stock['DEPOT','meal'],tank_l=stock['TANK','water'],cabinet_wh=stock['CABINET','power'],order_queue=len(queue),pending_meals=sum(o[2] for o in queue),pending_order_ids=';'.join(o[0] for o in queue),oldest_order_age_days=(day-queue[0][1]) if queue else 0,opening_queue_ids=opening_queue,**{'opening_'+k:v for k,v in opening.items()}))
 return log,daily,dict(scenario=name,initial=dict(start),end=dict(totals()),consumed=dict(sinks),unfulfilled_orders=[dict(id=o[0],requested_day=o[1],meal=o[2],drink=o[3]) for o in queue],actual_capacity=None,pending_cereal_orders=[dict(id=o[0],requested_day=o[1],grams=o[2]) for o in pending_cereal],service_recoveries=service_recovery),list(reservations.values()),facility_records,vehicle_records,list(clinical_cases.values()),clinical_events,staff_intervals,meal_records,cold_records,meal_plan
def summarize(n,ll,dd,ss,rr,ff,vv):
 return {**ss,'planned_meal_ok':sum(x['meal_planned_ok'] for x in dd),'planned_meal_blocked':sum(x['planned_meal_blocked'] for x in dd),'cereal_ration_ok':sum(x['cereal_ration_ok'] for x in dd),'cereal_unmet_g':sum(x['cereal_g_blocked'] for x in dd),'supplemental_ok_days':sum(x['supplemental_ok'] for x in dd),'direct_water_blocked_l':sum(x['water_blocked'] for x in dd),'direct_energy_blocked_wh':sum(x['power_blocked'] for x in dd),'ride_blocked':sum(x['ride_blocked'] for x in dd),'backup_ride_ok':sum(x['backup_ride_ok'] for x in dd),'facility_closed_days':sum(x['facility_closed'] for x in dd),'freight_trips':len(vv),'maximum_queue':max(x['order_queue'] for x in dd),'cereal_queue_final':dd[-1]['pending_cereal_orders']}
def run():
 original=old['scenario_inputs']['H13_BASE_56'];original={**original,'staff_absent':{int(k):v for k,v in original['staff_absent'].items()}}
 phys=old['scenario_inputs']['BOUNDARY_RIGHTS_CEREAL_RETRY_112'];phys={**phys,'staff_absent':{int(k):v for k,v in phys['staff_absent'].items()}}
 full={'protein_chilled_g':1200,'pulse_dry_g':0,'veg_fresh_g':1920,'veg_preserved_g':0,'fruit_fresh_g':1200,'fruit_preserved_g':0,'oil_g':200}
 mixed={'protein_chilled_g':800,'pulse_dry_g':160,'veg_fresh_g':1280,'veg_preserved_g':640,'fruit_fresh_g':800,'fruit_preserved_g':400,'oil_g':200}
 stable={'protein_chilled_g':0,'pulse_dry_g':480,'veg_fresh_g':0,'veg_preserved_g':1920,'fruit_fresh_g':0,'fruit_preserved_g':1200,'oil_g':200}
 basecfg={**phys,'food_mode':True,'daily_primary_freight_slots':3,'daily_backup_freight_slots':3,'worker_break_permission':True,'allocation_rotation':True,'retry_cereal_order':True,'cereal_demand_driven':True,'grocery_payload_g':20000}
 cfgs={'REFERENCE_W137_56':original,
 'FULL_FRESH_112':{**basecfg,'grocery_daily_g':full},
 'MIXED_112':{**basecfg,'grocery_daily_g':mixed},
 'STABLE_112':{**basecfg,'grocery_daily_g':stable},
 'MIXED_NO_SUB_112':{**basecfg,'grocery_daily_g':mixed,'allow_substitution':False},
 'MIXED_COLD_FAIL_112':{**basecfg,'grocery_daily_g':mixed,'grocery_first_day_extra_g':{'protein_chilled_g':1000},'cold_forced_failure_days':[1]+list(range(14,18))+list(range(68,72))},
 'STABLE_COLD_FAIL_112':{**basecfg,'grocery_daily_g':stable,'cold_forced_failure_days':[1]+list(range(14,18))+list(range(68,72))},
 'SHORT_112':{**basecfg,'grocery_daily_g':{g:int(v*.65) for g,v in mixed.items()}},
 'SHORT_FIXED_PRIORITY_112':{**basecfg,'grocery_daily_g':{g:int(v*.65) for g,v in mixed.items()},'allocation_rotation':False},
 'NO_BREAK_112':{**basecfg,'grocery_daily_g':mixed,'worker_break_permission':False},
 'LOW_FREIGHT_112':{**basecfg,'grocery_daily_g':mixed,'daily_primary_freight_slots':1,'daily_backup_freight_slots':1},
 }
 logs=[];days=[];res=[];fac=[];vehicles=[];cases=[];clinical=[];staff=[];meals=[];cold=[];plans=[];summary=[]
 for n,c in cfgs.items():
  ll,dd,ss,rr,ff,vv,cc,ce,st,mm,cr,mp=execute(n,c)
  logs+=ll;days+=dd;res+=rr;fac+=ff;vehicles+=vv;cases+=cc;clinical+=ce;staff+=st;meals+=mm;cold+=cr;plans+=mp
  ss.update(days=len(dd),planned_meal_ok=sum(r['meal_planned_ok'] for r in dd),individual_ok=sum(r['status']=='fulfilled' for r in mm),individual_blocked=sum(r['status']=='blocked' for r in mm),individual_total=len(mm),substituted_meals=sum(r['status']=='fulfilled' and bool(r['substitutions']) for r in mm),actual_grain_consumed_g=sum(r['grain_g'] for r in mm),actual_protein_group_g=sum(r['protein_g'] for r in mm),actual_oil_g=sum(r['oil_g'] for r in mm),grocery_waste_g=sum(r['quantity'] for r in ll if r['destination']=='GROCERY-WASTE' and r['status']=='ok'),direct_water_blocked_l=sum(r['water_blocked'] for r in dd),direct_power_blocked_wh=sum(r['power_blocked'] for r in dd),cold_off_node_days=sum(not r['cold_candidate_ok'] for r in cr),ride_blocked=sum(r['ride_blocked'] for r in dd),clinic_original_failed=sum(r['initial']=='blocked' for r in cc),clinic_recovered=sum(r['eventual']=='rebooked_fulfilled' for r in cc),clinic_final_unserved=sum(r['eventual'] not in ('fulfilled','rebooked_fulfilled') for r in cc),per_person={p['id']:{'ok':sum(r['actor']==p['id'] and r['status']=='fulfilled' for r in mm),'blocked':sum(r['actor']==p['id'] and r['status']=='blocked' for r in mm)} for p in f['people']})
  summary.append(ss)
  print(n,ss['individual_ok'],ss['individual_total'],ss['substituted_meals'],ss['grocery_waste_g'],ss['clinic_original_failed'],ss['clinic_recovered'],flush=True)
 checks={}
 def ck(k,v):checks[k]=bool(v);assert v,k
 q={s['scenario']:s for s in summary}
 prior=next(s for s in old['summary'] if s['scenario']=='H13_BASE_56')
 ck('W137_27_conditions_preserved',len(old['summary'])==27 and all(old['checks'].values()))
 ck('W137_exact_56_reference',q['REFERENCE_W137_56']['planned_meal_ok']==prior['planned_meal_ok']==448 and q['REFERENCE_W137_56']['clinic_original_failed']==prior['consult_original_failed']==2)
 ck('fixed_8_original_41',len(res)==sum(s['days'] for s in summary)*41 and len({(r['scenario'],r['reservation_id']) for r in res})==len(res) and {r['actor'] for r in res}=={x['id'] for x in f['people']})
 ck('all_24_individual_meals_each_day',len(meals)==sum(s['days']*24 for s in summary if s['scenario']!='REFERENCE_W137_56') and len({(m['scenario'],m['meal_id']) for m in meals})==len(meals))
 ck('8_original_and_16_additional_daily',sum(m['original'] for m in meals)==sum(s['days']*8 for s in summary if s['scenario']!='REFERENCE_W137_56'))
 ck('no_legacy_abstract_food_double_count',not any(r['scenario']!='REFERENCE_W137_56' and r['action'] in ('cereal-ration-proxy','planned-cook','next-day-prep','supplemental-meal-budget-not-actor') and r['status']=='ok' for r in logs))
 ck('per_group_mass_exact',all(m['grain_g']==m['grain'] and m['protein_g'] in (20,50) and m['vegetable_g']==80 and m['fruit_g']==50 and m['oil_g']==m['oil'] and m['water_l']==1 and m['energy_wh']==15 and m['source_lots'] for m in meals if m['status']=='fulfilled'))
 ck('all_units_lot_conserved',all(all(s['initial'][u]==s['end'][u]+s['consumed'].get(u,0) for u in s['initial']) for s in summary))
 ck('all_integer_slots',all(x['freight_trips']<=x['freight_slots'] for x in days))
 ck('no_reset_season_year',all(all(curr['opening_'+k]==prev[k] for k in ('depot_meals','tank_l','cabinet_wh','home_raw','home_ready','home_packed','depot_cereal_g','external_cereal_g','external_meals','pipe_water_remaining_l','tanker_water_remaining_l')) and curr['opening_queue_ids']==prev['pending_order_ids'] and curr['opening_cereal_ids']==prev['pending_cereal_ids'] for n in cfgs for prev,curr in zip([d for d in days if d['scenario']==n],[d for d in days if d['scenario']==n][1:]) if curr['day']%14==0))
 ck('substitution_effect',q['MIXED_112']['individual_ok']>q['MIXED_NO_SUB_112']['individual_ok'])
 ck('cold_failure_quarantine',any(r['scenario']=='MIXED_COLD_FAIL_112' and r['action']=='grocery-quarantine-cold' and r['quantity']>0 for r in logs))
 ck('no_worker_break_declines',q['NO_BREAK_112']['individual_ok']<q['MIXED_112']['individual_ok'])
 ck('finite_shortage_declines',q['SHORT_112']['individual_ok']<q['MIXED_112']['individual_ok'])
 ck('finite_freight_constraint',q['LOW_FREIGHT_112']['individual_ok']<q['MIXED_112']['individual_ok'])
 ck('no_expired_food_consumed',all(int(r['day'])-int(lot.split(':')[2])<SHELF[r['unit']] for r in logs if r['action']=='individual-consume' and r['unit'] in GROUPS for lot in r['lot_ids'].split(';') if lot.startswith('init:FOOD_FUTURE:')))
 def save(n,rows,compress=False):
  if not rows:return
  b=io.StringIO(newline='');w=csv.DictWriter(b,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows);data=b.getvalue().encode()
  if compress:
   with open(P/n,'wb') as fp:
    with gzip.GzipFile(filename='',fileobj=fp,mode='wb',mtime=0) as gz:gz.write(data)
  else:(P/n).write_bytes(data)
 save('daily.csv',days);save('individual-meals.csv.gz',meals,True);save('meal-plans.csv.gz',plans,True);save('ledger.csv.gz',logs,True);save('reservations.csv.gz',res,True);save('vehicles.csv.gz',vehicles,True);save('facilities.csv.gz',fac,True);save('clinical-cases.csv',cases);save('clinical-events.csv',clinical);save('staff-intervals.csv',staff);save('cold-ledger.csv',cold)
 out={'scope':'synthetic separate food group recipe mass and person-level serving; not nutrition, actual food safety, clinic qualification, real capacity or gameplay','source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (old_path,old_result)},'scenario_inputs':cfgs,'checks':checks,'summary':summary,'actual_capacity':None,'actual_district_country_id':None}
 (P/'results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
 print('checks',len(checks))
if __name__=='__main__':run()
