import csv,json,hashlib,subprocess,collections
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent;BASE='45781b1303f221d1689632aa636aaeecbb51374d'
def J(x):return json.load(open(x))
def C(x):return list(csv.DictReader(open(x)))
refs={'fixture':('world-district-country-conditions-r01','w131-life/fixture.json'),'events':('world-district-country-conditions-r01','w131-life/event-log.csv'),'layout':('world-reference-production-evidence-r01','w132-district/design-candidate.json'),'seats':('world-local-mesh-and-supply-evidence-r01','w133-root/adaptive-breakfast-results.json'),'water':('world-local-mesh-and-supply-evidence-r01','w133-water/storage-outage-14d.csv'),'delivery':('world-local-mesh-and-supply-evidence-r01','w133-root/joint-delivery-screen.csv')}
source={};paths={}
for k,(folder,f) in refs.items():
 path=W/f
 if not path.exists():path=W.parent/folder/f
 paths[k]=path;data=path.read_bytes()
 blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
 repo=W/'livs-geo-cache'
 if repo.exists():
  actual=subprocess.check_output(['git','-C',str(repo),'rev-parse',BASE+':docs/design/'+folder+'/'+f],text=True).strip()
  assert actual==blob
 source[k]={'path':'docs/design/'+folder+'/'+f,'commit':BASE,'blob':blob,'sha256':hashlib.sha256(data).hexdigest()}
f=J(paths['fixture']);events=[r for r in C(paths['events']) if r['scenario']=='normal'];assert len(events)==41 and len(f['people'])==8
layout=J(paths['layout']);assert len(layout['nine_reservation_mappings'])==9 and all(r['original_retained'] for r in layout['nine_reservation_mappings'])
seats=J(paths['seats']);assert all(r['conditional_group_fit'] for r in seats['rows'] if r['mode']=='adaptive')
assert {x['actor_id'] for x in events if x['action']=='meal' and x['start_min']=='390'}==set(seats['hypothetical_profiles_not_actual_people'])
water_old=next(r for r in C(paths['water']) if r['country_id']=='P147' and r['local_share']=='0.5' and r['storage_initial_days']=='3' and r['condition']=='3d_pipe_plus_7d_drought')
transport_old=next(r for r in C(paths['delivery']) if r['country_id']=='P147' and r['scenario']=='road_all_daily_gross_outage')
# Boundary labels only. No true district-national assignment or scaled capacity.
cases={'normal':{},'road-delay':{'road_days':[3,4,5]},'power':{'power_days':[4,5,6]},'water':{'water_days':[4,5,6]},'combined':{'road_days':[3,4,5],'power_days':[4,5,6],'water_days':[4,5,6]},'combined-reserve':{'road_days':[3,4,5],'power_days':[4,5,6],'water_days':[4,5,6],'reserve':True}}
nodes=['D-HOME','D-STORE','D-CLINIC','D-WORK','D-SCHOOL','D-SERVICE']
# rates/capacity entirely artificial. Base 3 planned home meals ready + 2 packed.
def execute(name,cfg):
 reserve=cfg.get('reserve',False);stock=collections.defaultdict(int);lots={};log=[];daily=[];queue=[];orders=set();sinks=collections.Counter();initial=collections.Counter();lot_initial=collections.Counter();lot_sinks=collections.Counter()
 caps={('DEPOT','meal'):192,('D-STORE','meal'):48,('D-HOME','raw'):30,('D-HOME','ready'):30,('D-HOME','packed'):12,('D-SERVICE','meal'):48,('DEPOT','drink'):96,('D-STORE','drink'):24,('D-HOME','drink'):24,('TANK','water'):600 if reserve else 220,('CABINET','power'):7500 if reserve else 2500}
 for n in nodes:
  caps[n,'water']=40 if n=='D-HOME' else 20
  caps[n,'power']=1000
 def init(n,u,q):
  stock[n,u]+=q;initial[u]+=q
  if u in ('meal','raw','ready','packed','drink') and q:
   lots[n,u]=[(f'init:{n}:{u}',q)];lot_initial[f'init:{n}:{u}']+=q
 init('EXTERNAL','meal',cfg.get('meal_source_cap',14*24+48));init('EXTERNAL','drink',14*3+12)
 init('PIPE','water',cfg.get('water_source_cap_l',14*200));init('GRID','power',14*2500)
 for n,u,q in [('DEPOT','meal',96 if reserve else 48),('DEPOT','drink',24 if reserve else 12),('D-STORE','meal',24),('D-STORE','drink',9),('D-HOME','raw',3),('D-HOME','ready',3),('D-HOME','packed',2),('D-SERVICE','meal',16),('TANK','water',600 if reserve else 200),('CABINET','power',7500 if reserve else 2500)]:init(n,u,q)
 unit=lambda u:'meal_equiv' if u in ('meal','raw','ready','packed') else u
 def record(day,minute,action,frm,to,u,q,status='ok',lotids='',reason='',actor=''):
  log.append(dict(scenario=name,day=day,minute=minute,world_us=str((day*1440+minute)*60000000),action=action,actor=actor,source=frm,destination=to,unit=unit(u),quantity=q,status=status,lot_ids=lotids,reason=reason))
 def move(day,t,action,a,b,u,q,ou=None,exact=True):
  if q==0:return 0
  ou=ou or u;possible=min(q,stock[a,u],caps.get((b,ou),10**9)-stock[b,ou])
  if exact and possible!=q or possible<=0:
   record(day,t,action,a,b,u,q,'blocked',reason='stock_or_capacity');return 0
  ids=[]
  if unit(u) in ('meal_equiv','drink'):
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
  if unit(u) in ('meal_equiv','drink'):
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
   if unit(u) in ('meal_equiv','drink'):assert q==sum(k for _,k in lots.get((n,u),[]))
   v[unit(u)]+=q
  for entries in lots.values():
   for lid,n in entries:lot_current[lid]+=n
  assert lot_initial==lot_current+lot_sinks,(name,lot_initial,lot_current,lot_sinks)
  return v
 start=totals()
 for day in range(14):
  d0=len(log)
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
  if day not in cfg.get('water_days',[]):move(day,305,'pipe-input','PIPE','TANK','water',200,exact=False)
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
    consume(day,1040,'D-SERVICE','meal',16,'supplemental-meal-budget-not-actor')
    move(day,1050,'supplemental-household-allocation','D-STORE','D-HOME','meal',5,'raw');supplemental=True
   t=int(e['start_min']);a=e['action'];n=e['place_id'];p=e['actor_id']
   record(day,t,'plan-replay:'+a,n,n,'meal',0,'observed',reason='W131:'+e['status'],actor=p)
   # W131 blocked plans retained, not silently made successful.
   if e['status']!='ok':record(day,t,'original-blocked:'+a,n,n,'meal',0,'blocked',reason=e['reason'],actor=p);continue
   if a=='meal':consume(day,t,'D-HOME','ready',1,'planned-meal',p)
   elif a=='lunch_packed':consume(day,t,'D-HOME','packed',1,'planned-packed',p)
   elif a=='wash':supply(day,t,n,'water',6,'wash',p)
   elif a=='work':supply(day,t,n,'power',(int(e['end_min'])-t)*2,'work',p)
   elif a=='consult':supply(day,t,n,'water',5,'consult',p)
   elif a=='school':supply(day,t,n,'water',5,'school',p)
   elif a=='shift':supply(day,t,n,'power',120,'shift',p)
   elif a=='purchase' and p.endswith('-aya'):
    # original 3 food +3 drinks from store, explicit delivery to home inventory at 17:00.
    if stock[n,'meal']>=3 and stock[n,'drink']>=3 and stock['D-HOME','raw']+3<=caps['D-HOME','raw'] and stock['D-HOME','drink']+3<=caps['D-HOME','drink']:
     # carry is explicit and regularized, not charging budget.
     move(day,t,'purchase','D-STORE','CARRY','meal',3);move(day,t,'purchase','D-STORE','CARRY','drink',3)
     move(day,1020,'carry-home','CARRY','D-HOME','meal',3,'raw');move(day,1020,'carry-home','CARRY','D-HOME','drink',3)
    else:record(day,t,'purchase',n,'D-HOME','meal',3,'blocked',reason='stock_or_capacity',actor=p)
   elif a=='cook':cook(day,t,3,[('ready',3)],'planned-cook',4,180)
  # New aggregate provisioning is not a plan/action for the 8 IDs. Remaining 16 of nominal 24 meal units.
  assert supplemental
  consume(day,1230,'D-HOME','drink',3,'household-drink-budget')
  cook(day,1290,5,[('ready',3),('packed',2)],'next-day-prep',10,300)
  # budget auxiliary service draws to bring more facilities into comparison, not physiological demand.
  for n,q in [('D-CLINIC',10),('D-WORK',15),('D-STORE',8),('D-SERVICE',16)]:supply(day,1300,n,'water',q,'aux-service')
  end=totals()
  for u in start:assert start[u]==end[u]+sinks[u],(name,day,u,start[u],end[u],sinks[u])
  dl=log[d0:];log[d0:]=sorted(dl,key=lambda x:x['minute']);daily.append(dict(scenario=name,day=day,meal_planned_ok=sum(x['status']=='ok' for x in dl if x['action'] in ('planned-meal','planned-packed')),planned_meal_blocked=sum(x['status']=='blocked' for x in dl if x['action'] in ('planned-meal','planned-packed')),supplemental_ok=int(any(x['action']=='supplemental-meal-budget-not-actor' and x['status']=='ok' for x in dl)),water_blocked=sum(x['quantity'] for x in dl if x['unit']=='water' and x['destination']=='CONSUMED' and x['status']=='blocked'),power_blocked=sum(x['quantity'] for x in dl if x['unit']=='power' and x['destination']=='CONSUMED' and x['status']=='blocked'),depot_meals=stock['DEPOT','meal'],tank_l=stock['TANK','water'],cabinet_wh=stock['CABINET','power'],order_queue=len(queue),pending_meals=sum(o[2] for o in queue)))
 return log,daily,dict(scenario=name,initial=dict(start),end=dict(totals()),consumed=dict(sinks),unfulfilled_orders=[dict(id=o[0],requested_day=o[1],meal=o[2],drink=o[3]) for o in queue],actual_capacity=None)
if __name__=='__main__':
 logs=[];days=[];summary=[]
 for sc,cfg in cases.items():
  a,b,c=execute(sc,cfg);logs+=a;days+=b;summary.append(c)
 for name,rows in [('ledger.csv',logs),('daily.csv',days)]:
  with open(P/name,'w',newline='') as fo:
   w=csv.DictWriter(fo,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 checks={'41_original_actions':len(events)==41,'8_people':len(f['people'])==8,'84_days':len(days)==84,'all_original_plan_rows_replayed':sum(x['action'].startswith('plan-replay:') for x in logs)==6*14*41,'no_negative':all(x['quantity']>=0 for x in logs),'road_delay_rejected':any(x['reason']=='road_closed' for x in logs),'power_outage':any(x['reason']=='grid-out' for x in logs),'water_outage':any(x['reason']=='pipe-out' for x in logs),'normal_meals_all':sum(x['meal_planned_ok'] for x in days if x['scenario']=='normal')==112,'combined_fails':sum(x['planned_meal_blocked'] for x in days if x['scenario']=='combined')>0}
 caplog,capdays,capsummary=execute('cap-negative',{'meal_source_cap':0,'water_source_cap_l':0})
 checks['finite_boundary_cap_rejects']=any(x['action']=='road-delivery' and x['status']=='blocked' for x in caplog) and sum(x['planned_meal_blocked'] for x in capdays)>0 and sum(x['water_blocked'] for x in capdays)>0
 _,same,eq=execute('normal',{'meal_source_cap':384,'water_source_cap_l':2800})
 checks['default_cap_unchanged']=same==[x for x in days if x['scenario']=='normal'] and eq==summary[0]
 print(checks)
 assert all(checks.values())
 out={'scope':'synthetic design resource ledger; no actual location, game, actual nutrition or capacity','source':source,'scenario_inputs':cases,'boundary':{'national_id':None,'regional_reference_only':'P147 hypothetical pipeline loss and road load comparison','prior_water':water_old,'prior_delivery':transport_old,'mapping':'scale-free failure labels only; district quantities independent'},'summary':summary,'checks':checks,'world_clock':f['clock'],'people_ids':[x['id'] for x in f['people']],'layout_reservations':layout['nine_reservation_mappings'],'adaptive_selected_rows':[r for r in seats['rows'] if r['mode']=='adaptive'],'original_initial_reference':f['initial'],'unit_contract':{'meal_equiv':'abstract single meal unit (not calories)','drink':'count','water':'L','power':'Wh (energy, not power in W)'},'actual_capacity':None}
 (P/'results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
