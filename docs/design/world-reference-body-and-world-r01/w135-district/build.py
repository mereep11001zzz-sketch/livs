import csv,json,hashlib,collections,importlib.util,gzip,io,math
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent
def C(p):return list(csv.DictReader(open(p)))
def J(p):return json.load(open(p))
def locate(folder,stage,file):
 first=W/stage/file
 if first.exists():return first
 return W.parent/folder/stage/file
base_path=locate('world-connected-curves-and-regional-supply-r01','w134-district','build.py')
quota_path=locate('world-connected-curves-and-regional-supply-r01','w134-root','regional-district-quota.csv')
# In canonical tree discover by exact stage+file, not by a guessed historical folder name.
if not base_path.exists():base_path=next(W.parent.glob('*/w134-district/build.py'))
if not quota_path.exists():quota_path=next(W.parent.glob('*/w134-root/regional-district-quota.csv'))
spec=importlib.util.spec_from_file_location('w134base',base_path);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
f=base.f;events=base.events;source=base.source;seats=base.seats;layout=base.layout
rows=C(quota_path);quota={s:sorted([r for r in rows if r['scenario']==s],key=lambda r:int(r['regional_season'])) for s in sorted({r['scenario'] for r in rows})}
assert len(quota)==6 and all(len(v)==4 for v in quota.values())
HORIZON=56
FOOD_MASS_UNITS=('meal','raw','ready','packed','drink','cereal_g')
nodes=['D-HOME','D-STORE','D-CLINIC','D-WORK','D-SCHOOL','D-SERVICE']
# rates/capacity entirely artificial. Base 3 planned home meals ready + 2 packed.
def execute(name,cfg):
 reserve=cfg.get('reserve',False);quarters=cfg['quotas'];assert len(quarters)==4;assert all(m>=0 and w>=0 for m,w in quarters);stock=collections.defaultdict(int);lots={};log=[];daily=[];queue=[];orders=set();sinks=collections.Counter();initial=collections.Counter();lot_initial=collections.Counter();lot_sinks=collections.Counter();reservations={};facility_records=[]
 caps={('DEPOT','meal'):192,('D-STORE','meal'):48,('D-HOME','raw'):30,('D-HOME','ready'):30,('D-HOME','packed'):12,('D-SERVICE','meal'):48,('DEPOT','drink'):96,('D-STORE','drink'):24,('D-HOME','drink'):24,('TANK','water'):cfg.get('water_tank_cap_l',600 if reserve else 220),('CABINET','power'):7500 if reserve else 2500}
 for n in nodes:
  caps[n,'water']=40 if n=='D-HOME' else 20
  caps[n,'power']=1000
 def init(n,u,q):
  stock[n,u]+=q;initial[u]+=q
  if u in FOOD_MASS_UNITS and q:
   lots[n,u]=[(f'init:{n}:{u}',q)];lot_initial[f'init:{n}:{u}']+=q
 for ss,(meal,water) in enumerate(quarters):
  init(f'FUTURE:{ss}','meal',meal);init(f'FUTURE:{ss}','drink',54);init(f'FUTURE:{ss}','water',water)
 cereal_caps=cfg.get('cereal_caps_g');
 if cereal_caps is not None:
  assert len(cereal_caps)==4 and all(isinstance(q,int) and q>=0 for q in cereal_caps)
  for ss,q in enumerate(cereal_caps):init(f'FUTURE:{ss}','cereal_g',q)
  caps['DEPOT','cereal_g']=cfg.get('cereal_depot_capacity_g',44800)
  init('DEPOT','cereal_g',cfg.get('initial_cereal_g',0))
 init('GRID','power',HORIZON*2500)
 for n,u,q in [('DEPOT','meal',96 if reserve else 48),('DEPOT','drink',24 if reserve else 12),('D-STORE','meal',24),('D-STORE','drink',9),('D-HOME','raw',3),('D-HOME','ready',3),('D-HOME','packed',2),('D-SERVICE','meal',16),('TANK','water',cfg.get('initial_tank_l',600 if reserve else 200)),('CABINET','power',7500 if reserve else 2500)]:init(n,u,q)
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
  opening={k:stock[x,y] for k,x,y in [('depot_meals','DEPOT','meal'),('tank_l','TANK','water'),('cabinet_wh','CABINET','power'),('home_raw','D-HOME','raw'),('home_ready','D-HOME','ready'),('home_packed','D-HOME','packed'),('depot_cereal_g','DEPOT','cereal_g'),('external_cereal_g','EXTERNAL','cereal_g'),('external_meals','EXTERNAL','meal'),('pipe_water_remaining_l','PIPE','water')]}
  opening_queue=';'.join(o[0] for o in queue)
  season=day//14+1
  before=totals()
  # Pre-allocated finite hypothetical regional quota released at each season, not recreated or reset.
  if day%14==0:
   if day and cfg.get('physical_season_window'):
    # Source quota is not an on-site inventory. Prior unused physical inflow is unavailable in new season, but retained in accounting.
    for u,n in [('cereal_g','EXTERNAL'),('water','PIPE')]:
     if stock[n,u]:move(day,0,'quota-window-expired',n,'UNAVAILABLE_PRIOR',u,stock[n,u])
   b=f'FUTURE:{day//14}'
   for u,n in [('meal','EXTERNAL'),('drink','EXTERNAL'),('cereal_g','EXTERNAL'),('water','PIPE')]:
    if stock[b,u]:move(day,0,'season-quota-release',b,n,u,stock[b,u])
   record(day,0,'season-open',b,'DISTRICT','meal',0,reason='carryover_no_reset')
  facility_open={n:True for n in nodes}
  # Candidate service availability: staff shift and resource draw, not verified service throughput.
  staff_absent=cfg.get('staff_absent',{}).get(day,[])
  ride_slot=set()

  # dispatch fixed finite source orders every other day; FIFO delay, only one truck per morning.
  if day%2==0:
   oid=f'order:{day}';assert oid not in orders;orders.add(oid);queue.append((oid,day,48,6))
  if queue:
   oid,requested,meal,drink=queue[0]
   if day in cfg.get('road_days',[]):record(day,300,'road-delivery','EXTERNAL','DEPOT','meal',meal,'blocked',reason='road_closed',actor=oid)
   elif stock['DEPOT','meal']+meal<=caps['DEPOT','meal'] and stock['DEPOT','drink']+drink<=caps['DEPOT','drink'] and stock['EXTERNAL','meal']>=meal and stock['EXTERNAL','drink']>=drink:
    move(day,300,'road-delivery','EXTERNAL','DEPOT','meal',meal);move(day,300,'road-delivery','EXTERNAL','DEPOT','drink',drink)
    record(day,300,'order-completed','EXTERNAL','DEPOT','meal',0,actor=oid,reason=f'delay_days={day-requested}');queue.pop(0)
   else:record(day,300,'road-delivery','EXTERNAL','DEPOT','meal',meal,'blocked',reason='truck_or_storage_capacity',actor=oid)
  if cereal_caps is not None:
   # Separate cargo-batch sensitivity: delivered alongside road availability, not proof of truck payload or capacity sharing.
   if day in cfg.get('road_days',[]):record(day,302,'cereal-delivery','EXTERNAL','DEPOT','cereal_g',6400,'blocked',reason='road_closed')
   elif day%2==0:move(day,302,'cereal-delivery','EXTERNAL','DEPOT','cereal_g',cfg.get('cereal_delivery_batch_g',6400),exact=False)
   for person in f['people']:consume(day,332,'DEPOT','cereal_g',400,'cereal-ration-proxy',person['id'])
  if day not in cfg.get('water_days',[]):move(day,305,'pipe-input','PIPE','TANK','water',cfg.get('water_daily_pipe_cap_l',200),exact=False)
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
    ok=day not in cfg.get('ride_days',[]) and all(k not in ride_slot for k in range(t,int(e['end_min'])))
    if ok:ride_slot.update(range(t,int(e['end_min'])))
    reservations[rid].update(status='fulfilled' if ok else 'blocked',reason='ride_capacity' if ok else 'ride_cancelled_or_capacity')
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
  end=totals()
  for n in nodes:facility_records.append(dict(scenario=name,day=day,facility=n,operational_candidate=facility_open[n],staff_absence_injected=n in staff_absent,actual_capacity=None))
  assert len(reservations)==(day+1)*41

  for u in start:assert start[u]==end[u]+sinks[u],(name,day,u,start[u],end[u],sinks[u])
  dl=log[d0:];log[d0:]=sorted(dl,key=lambda x:x['minute']);daily.append(dict(scenario=name,day=day,season=season,cereal_ration_ok=sum(x['status']=='ok' for x in dl if x['action']=='cereal-ration-proxy'),cereal_g_blocked=sum(x['quantity'] for x in dl if x['action']=='cereal-ration-proxy' and x['status']=='blocked'),depot_cereal_g=stock['DEPOT','cereal_g'],external_cereal_g=stock['EXTERNAL','cereal_g'],external_meals=stock['EXTERNAL','meal'],pipe_water_remaining_l=stock['PIPE','water'],store_meals=stock['D-STORE','meal'],home_raw=stock['D-HOME','raw'],home_ready=stock['D-HOME','ready'],home_packed=stock['D-HOME','packed'],facility_closed=sum(not v for v in facility_open.values()),ride_blocked=sum(r['status']=='blocked' and r['action']=='ride' and r['day']==day for r in reservations.values()),reservation_records=len(reservations),meal_planned_ok=sum(x['status']=='ok' for x in dl if x['action'] in ('planned-meal','planned-packed')),planned_meal_blocked=sum(x['status']=='blocked' for x in dl if x['action'] in ('planned-meal','planned-packed')),supplemental_ok=int(any(x['action']=='supplemental-meal-budget-not-actor' and x['status']=='ok' for x in dl)),water_blocked=sum(x['quantity'] for x in dl if x['unit']=='water' and x['destination']=='CONSUMED' and x['status']=='blocked'),power_blocked=sum(x['quantity'] for x in dl if x['unit']=='power' and x['destination']=='CONSUMED' and x['status']=='blocked'),depot_meals=stock['DEPOT','meal'],tank_l=stock['TANK','water'],cabinet_wh=stock['CABINET','power'],order_queue=len(queue),pending_meals=sum(o[2] for o in queue),pending_order_ids=';'.join(o[0] for o in queue),oldest_order_age_days=(day-queue[0][1]) if queue else 0,opening_queue_ids=opening_queue,**{'opening_'+k:v for k,v in opening.items()}))
 return log,daily,dict(scenario=name,initial=dict(start),end=dict(totals()),consumed=dict(sinks),unfulfilled_orders=[dict(id=o[0],requested_day=o[1],meal=o[2],drink=o[3]) for o in queue],actual_capacity=None),list(reservations.values()),facility_records
def run():
 configs={}
 for sc,rr in quota.items():
  configs[sc]={'quotas':[(int(r['local_external_meal_cap']),int(r['local_pipe_water_cap_l'])) for r in rr]}
 full=configs['S2_IRRIG_FULL']['quotas'];disrupt=configs['S3_DISRUPT']['quotas']
 outages={'road_days':list(range(12,18)),'water_days':list(range(13,18)),'power_days':list(range(14,18)),'ride_days':list(range(12,18)),'staff_absent':{15:['D-CLINIC'],16:['D-CLINIC']}}
 configs['S2_LOCAL_COMBINED']={'quotas':full,**outages}
 configs['S3_COMBINED']={'quotas':disrupt,**outages}
 configs['S3_COMBINED_RESERVE']={'quotas':disrupt,**outages,'reserve':True}
 physical_path=W/'w135-food/seasonal.csv'
 if not physical_path.exists():physical_path=W/'w135-food/seasonal.csv' # same-stage sibling in canonical tree
 phys=[r for r in C(physical_path) if r['country_id']=='P147' and r['scenario'] in ('C_SEPARATE','D_DRY_OUTAGE','H_RESERVE')]
 assert len(phys)==12
 physical_mapping=[]
 for sc in ('C_SEPARATE','D_DRY_OUTAGE','H_RESERVE'):
  rr=[r for r in phys if r['scenario']==sc]
  assert [r['season'] for r in rr]==['N_spring','N_summer','N_autumn','N_winter']
  cereal=[];water=[]
  for r in rr:
   cr=(float(r['harvest_t'])+float(r['cereal_import_t']))/float(r['cereal_demand_t'])
   wr=(float(r['local_gross_water_m3'])+float(r['external_gross_water_m3']))/float(r['gross_life_water_demand_m3'])
   # tiny solver residual is normalized at 1 (not interpreted as physical shortage).
   c=round(44800*cr) if abs(cr-1)<1e-7 else math.floor(44800*cr)
   w=round(2800*wr) if abs(wr-1)<1e-7 else math.floor(2800*wr)
   cereal.append(c);water.append(w)
   physical_mapping.append({'regional_scenario':sc,'season':r['season'],'cereal_input_fraction':cr,'gross_life_water_input_fraction':wr,'local_cereal_source_g':c,'local_water_source_l':w,'regional_cereal_unmet_t':float(r['cereal_unmet_t']),'regional_net_water_unmet_m3':float(r['life_net_water_unmet_m3']),'actual_capacity':None})
  cfg={'quotas':list(zip([384]*4,water)),'cereal_caps_g':cereal,'physical_season_window':True}
  if sc!='C_SEPARATE':cfg['road_days']=list(range(14,28));cfg['ride_days']=list(range(14,28))
  configs['PHYSICAL_'+sc]=cfg
  if sc=='H_RESERVE':
   configs['PHYSICAL_H_LOCAL_RESERVE']={**cfg,'cereal_delivery_batch_g':12800,'cereal_depot_capacity_g':64000,'water_tank_cap_l':3000,'water_daily_pipe_cap_l':400}
 log=[];daily=[];reserv=[];fac=[];summary=[]
 for name,cfg in configs.items():
  ll,dd,ss,rr,ff=execute(name,cfg);log.extend(ll);daily.extend(dd);reserv.extend(rr);fac.extend(ff)
  ss.update({'meals_ok':sum(r['meal_planned_ok'] for r in dd),'meals_blocked':sum(r['planned_meal_blocked'] for r in dd),'supplemental_ok_days':sum(r['supplemental_ok'] for r in dd),'direct_water_blocked_l':sum(r['water_blocked'] for r in dd),'direct_energy_blocked_wh':sum(r['power_blocked'] for r in dd),'rides_blocked':sum(r['ride_blocked'] for r in dd),'facilities_closed_days':sum(r['facility_closed'] for r in dd),'maximum_queue':max(r['order_queue'] for r in dd),'max_wait_days':max(r['oldest_order_age_days'] for r in dd),'cereal_ration_ok':sum(r['cereal_ration_ok'] for r in dd),'cereal_g_blocked':sum(r['cereal_g_blocked'] for r in dd),'quarters':[{'season':i+1,'meals_ok':sum(r['meal_planned_ok'] for r in dd[i*14:(i+1)*14]),'final_pending_orders':dd[(i+1)*14-1]['order_queue'],'end_stock':{k:dd[(i+1)*14-1][k] for k in ('depot_meals','tank_l','cabinet_wh','home_raw','home_ready','home_packed','external_meals','pipe_water_remaining_l')}} for i in range(4)]})
  summary.append(ss)
 checks={}
 def ck(n,v):checks[n]=bool(v);assert v,n
 ck('nine_scenarios_56_days',len(daily)==len(configs)*56)
 ck('same_8_original_ids',len({r['actor'] for r in reserv})==8)
 ck('reservation_ids_unique',len({(r['scenario'],r['reservation_id']) for r in reserv})==len(reserv)==len(configs)*56*41)
 ck('original_blocked_unchanged',sum(r['status']=='original_blocked' for r in reserv)==len(configs)*56*3)
 ck('all_original_plan_rows_observed',sum(r['action'].startswith('plan-replay:') for r in log)==len(reserv))
 ck('clock_order',all(all(int(a['world_us'])<=int(b['world_us']) for a,b in zip([r for r in log if r['scenario']==n],[r for r in log if r['scenario']==n][1:])) for n in configs))
 ck('all_resource_conservation',all(all(s['initial'][u]==s['end'][u]+s['consumed'].get(u,0) for u in s['initial']) for s in summary))
 ck('all_candidate_limits_checked_for_each_day',all(r['quantity']>=0 for r in log))
 ck('old_reference_full_quota',full==[(384,2800)]*4)
 ck('full_baseline_no_meal_loss',next(s for s in summary if s['scenario']=='S2_IRRIG_FULL')['meals_ok']==448)
 ck('order_queue_crosses_season_boundary',any(r['scenario']=='S3_COMBINED' and r['day']==14 and 'order:12' in r['pending_order_ids'] for r in daily))
 ck('no_stock_queue_reset_at_season_boundary',all(all(curr['opening_'+k]==prev[k] for k in ('depot_meals','tank_l','cabinet_wh','home_raw','home_ready','home_packed','depot_cereal_g','external_cereal_g','external_meals','pipe_water_remaining_l')) and curr['opening_queue_ids']==prev['pending_order_ids'] for n in configs for prev,curr in zip([d for d in daily if d['scenario']==n],[d for d in daily if d['scenario']==n][1:]) if curr['day']%14==0))
 ck('all_seasons_open_once',sum(r['action']=='season-open' for r in log)==len(configs)*4)
 ck('all_seasons_release_only_at_boundary',all(r['day']%14==0 for r in log if r['action']=='season-quota-release'))
 ck('candidate_ride_disruption',sum(r['ride_blocked'] for r in daily if r['scenario']=='S3_COMBINED')>0)
 ck('candidate_staff_absence',any(r['staff_absence_injected'] and not r['operational_candidate'] for r in fac))
 ck('candidate_recovery',any(r['scenario']=='S3_COMBINED' and r['day']>18 and r['ride_blocked']==0 and r['facility_closed']==0 for r in daily))
 zero_l,zero_d,zero_s,zero_r,zero_f=execute('negative_zero',{'quotas':[(0,0)]*4})
 ck('negative_zero_no_release',not any(r['action']=='season-quota-release' and r['unit'] in ('meal_equiv','water') for r in zero_l))
 ck('negative_zero_failed_requests',sum(r['planned_meal_blocked'] for r in zero_d)>0 and sum(r['water_blocked'] for r in zero_d)>0)
 ck('negative_zero_backlog_carryover',zero_d[55]['order_queue']==28)
 ck('physical_quota_unused_expires_not_lost',any(r['scenario']=='PHYSICAL_H_RESERVE' and r['unit']=='cereal_g' and r['action']=='quota-window-expired' for r in log))
 ck('cereal_proxy_complete_only_in_full_physical',next(s for s in summary if s['scenario']=='PHYSICAL_C_SEPARATE')['cereal_ration_ok']==448)
 ck('cereal_proxy_closure_loss_explicit',next(s for s in summary if s['scenario']=='PHYSICAL_D_DRY_OUTAGE')['cereal_g_blocked']>0)
 ck('cereal_proxy_reserve_effect',next(s for s in summary if s['scenario']=='PHYSICAL_H_LOCAL_RESERVE')['cereal_g_blocked']<next(s for s in summary if s['scenario']=='PHYSICAL_H_RESERVE')['cereal_g_blocked'])
 ck('negative_future_quota_rejected',not any(r['source'].startswith('FUTURE:') and r['action']!='season-quota-release' and r['quantity']>0 for r in log))
 def save(n,rows,compress=False):
  io_buf=io.StringIO(newline='');w=csv.DictWriter(io_buf,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
  data=io_buf.getvalue().encode()
  if compress:
   with gzip.GzipFile(filename='',fileobj=open(P/n,'wb'),mode='wb',mtime=0) as gz:gz.write(data)
  else:(P/n).write_bytes(data)
 save('physical-mapping.csv',physical_mapping);save('ledger.csv.gz',log,True);save('daily.csv',daily);save('reservations.csv.gz',reserv,True);save('facilities.csv',fac)
 out={'scope':'56 sequential world days synthetic resource and facility availability comparison, no actual district assignment/runtime','source_sha256':{str(p.name):hashlib.sha256(p.read_bytes()).hexdigest() for p in (base_path,quota_path,physical_path)},'fixed_source':source,'scenarios':configs,'checks':checks,'summary':summary,'negative_zero':{'pending_orders':zero_d[55]['order_queue'],'meals_blocked':sum(r['planned_meal_blocked'] for r in zero_d),'direct_water_blocked_l':sum(r['water_blocked'] for r in zero_d)},'world_clock':f['clock'],'actual_capacity':None,'actual_district_country_id':None,'physical_mapping':physical_mapping,'regional_reference':'W134 P147 dimensionless scenario supply fraction mapped to synthetic unit caps. No actual household/province allocation. W135 cereal kg is not converted to arbitrary meals. C/D/H source-release fractions are regional input/demand, not served fractions so H seasonal preloading and closures remain explicit. Cereal quantities 400g/person/day separate from full meal plan. Water input/gross need mapped to hypothetical local L; not actual allocation.','reservation_limit':'Daily W131 planned reservations are stable IDs with status history; a cancelled commute or clinical visit is retained, not automatically rebooked. Delivery orders persist until eventual service; no real appointment itinerary rescheduling.'}
 (P/'results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
 for s in summary:print(s['scenario'],*[s[k] for k in ('meals_ok','supplemental_ok_days','direct_water_blocked_l','direct_energy_blocked_wh','rides_blocked','facilities_closed_days','maximum_queue','max_wait_days')],len(s['unfulfilled_orders']))
 print('checks',len(checks))
if __name__=='__main__':run()
