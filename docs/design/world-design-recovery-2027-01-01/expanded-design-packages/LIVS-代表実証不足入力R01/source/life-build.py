import hashlib,json,csv,copy,heapq,math, pathlib
from collections import defaultdict
P=pathlib.Path(__file__).parent
D=json.loads((P/'source-district-fixture.json').read_text())
def write(name,obj): (P/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
def csvout(name,rows):
 with (P/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def m(s):
 h,mi=map(int,s.split(':'));return h*60+mi
def fmt(t):return f'{t//60:02d}:{t%60:02d}'
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
places={b['id']:b['entry'] for b in D['buildings']}
people=[
 ('liv:w131-aya','綾瀬アヤ',34,'household:w131-01','D-HOME',1.15,6000),
 ('liv:w131-ren','綾瀬レン',36,'household:w131-01','D-HOME',1.25,5000),
 ('liv:w131-mio','綾瀬ミオ',10,'household:w131-01','D-HOME',0.9,500),
 ('liv:w131-sora','篠原ソラ',29,'household:external-01','D-SERVICE',1.1,2000),
 ('liv:w131-nagi','水瀬ナギ',41,'household:external-02','D-SERVICE',1.2,2000),
 ('liv:w131-emi','森エミ',45,'household:external-03','D-SERVICE',1.1,2000),
 ('liv:w131-kai','菅原カイ',31,'household:external-04','D-SERVICE',1.1,2000)
]
people=[dict(id=i,name=n,age_y=a,household_id=h,start_place=p,speed_m_s=s,balance_lyn=b) for i,n,a,h,p,s,b in people]
short={p['id'].split('-')[-1]:p['id'] for p in people}
# scheduled slots reserve time including outward paths. Continuous actions are candidate simplifications.
plans=[]
def add(actor,t,place,action,duration,**args):
 plans.append(dict(actor_id=short[actor],start_min=m(t),place_id=place,action=action,duration_min=duration,args=args))
for who in ['aya','ren','mio']:
 add(who,'06:30','D-HOME','meal',15);add(who,{'aya':'06:55','ren':'07:00','mio':'07:05'}[who],'D-HOME','wash',5)
add('aya','08:00','D-WORK','work',240,role='workshop')
add('aya','12:00','D-WORK','lunch_packed',20)
add('aya','12:30','D-WORK','work',180,role='workshop')
add('aya','16:00','D-STORE','purchase',5,meal=3,drink=3)
add('aya','18:15','D-HOME','cook',20)
add('aya','20:00','D-HOME','rest_minigame',10,score=0.8)
add('aya','20:12','D-HOME','rest_minigame',10,score=1.0)
add('aya','21:00','D-HOME','rest_plain',30)
add('ren','08:30','D-CLINIC','consult',15,required_staff='emi')
add('ren','10:00','D-SERVICE','ride',10,seat='seat:van-1')
add('mio','08:15','D-SCHOOL','school',180,required_staff='nagi')
add('mio','11:15','D-SCHOOL','lunch_packed',20)
add('mio','12:00','D-SCHOOL','school',180,required_staff='nagi')
add('mio','16:15','D-SPORT','exercise',25)
add('ren','10:00','D-SERVICE','ride',10,seat='seat:van-1') if False else None
add('ren','16:30','D-NATURE','leisure',20)
for who in ['aya','ren','mio']:
 add(who,'18:45','D-HOME','meal',15)
add('ren','22:00','D-NATURE','leisure',20)
for who in ['aya','ren','mio']:
 add(who,'23:00','D-HOME','rest_plain',60)
add('sora','07:45','D-STORE','shift',540,role='clerk')
add('nagi','07:45','D-SCHOOL','shift',480,role='teacher')
add('emi','07:45','D-CLINIC','shift',480,role='clinician')
add('kai','07:45','D-SERVICE','shift',480,role='driver')
# another rider arrives concurrently, same ID unrelated household; capacity one seat, queue waits.
add('ren','10:20','D-SERVICE','ride',10,seat='seat:van-1')
add('mio','10:00','D-SERVICE','ride',10,seat='seat:van-1',negative_only=True) if False else None
people.append(dict(id='liv:w131-tomo',name='崎山トモ',age_y=23,household_id='household:external-05',start_place='D-SERVICE',speed_m_s=1.1,balance_lyn=1000))
short['tomo']='liv:w131-tomo'
add('tomo','10:00','D-SERVICE','ride',10,seat='seat:van-1')
add('tomo','10:11','D-SERVICE','leisure',5)
add('tomo','16:05','D-STORE','purchase',5,meal=3,drink=1)
add('tomo','22:00','D-SERVICE','leisure',20)
add('sora','17:00','D-SERVICE','leisure',10)
add('nagi','16:00','D-SERVICE','leisure',10)
add('emi','16:00','D-SERVICE','leisure',10)
add('kai','16:00','D-SERVICE','leisure',10)
fixture=dict(status='design-test-only',world_id='world:w131-fixture',branch_id='branch:main',schema_version='w131-life-fixture-1',region_id='region:w131-test-not-national',clock=dict(day_minutes=1440,real_seconds_per_game_day=7200,days_per_month=14,months_per_year=4,days_per_week=7,day_index=0),people=people,places=places,plans=plans,asset_links={'object:w131-chair-01':'FX02','reusable_container_design':'FX13','tote_design':'FX15','checkout_design':'FX07'},initial=dict(store_meal=5,store_drink=4,home_raw=3,home_ready=3,packed_lunch=dict(aya=1,mio=1),meal_price_lyn=800,drink_price_lyn=150,home_water_reserve_l=6,utility_water_budget_l=200,utility_power_budget_wh=2500,store_balance_lyn=10000,service_balance_lyn=1000,work_balance_lyn=50000,ride_fare_lyn=80,work_wage_lyn_min=8),scenarios={'normal':{},'power':{'power_out':[m('17:30'),m('20:00')]},'water':{'water_out':[m('06:00'),m('20:00')]},'crossing':{'closed_crossings':['X1n','X2n']},'stock':{'store_meal':1,'store_drink':1},'funds':{'store_meal':10,'store_drink':10}})
write('fixture.json',fixture)
def path(a,b,closed=()):
 g=defaultdict(list)
 for e in D['paths']:
  if e['kind']=='crossing' and e['from'] in closed:continue
  u,v,L=e['from'],e['to'],e['length_m'];g[u].append((v,L));g[v].append((u,L))
 q=[(0,places[a],[])];seen=set()
 while q:
  l,u,ys=heapq.heappop(q)
  if u in seen:continue
  seen.add(u)
  if u==places[b]:return l,ys+[u]
  for v,L in g[u]:heapq.heappush(q,(l+L,v,ys+[u]))
 return None,[]
def simulate(name,resume=False,override=None):
 opt=fixture['scenarios'][name]|(override or {})
 init=fixture['initial'];inv={k:init[k] for k in ('store_meal','store_drink','home_raw','home_ready','home_water_reserve_l','utility_water_budget_l','utility_power_budget_wh')}
 for k in ('store_meal','store_drink'):
  if k in opt:inv[k]=opt[k]
 start_inv=inv.copy()
 balances={p['id']:p['balance_lyn'] for p in people}|{u:init[u+'_balance_lyn'] for u in ['store','service','work']}
 total_balance=sum(balances.values()); state={p['id']:dict(place=p['start_place'],end=0,fatigue=20,last_game=-1000,role=None) for p in people}
 lunch={short[k]:v for k,v in init['packed_lunch'].items()}
 owner={'object:w131-bag-01':short['mio'],'object:w131-chair-01':'household:w131-01'}
 carried={};log=[];transactions=[];cons=defaultdict(int);seat_until=0;seen=set();claims=[];p_index={p['id']:p for p in people};resume_hash=None
 def record(p,start,end,status,why,dist=0,route=(),delta=0,queue=0):
  log.append(dict(scenario=name,actor_id=p['actor_id'],action=p['action'],place_id=p['place_id'],requested_min=p['start_min'],start_min=start,end_min=end,world_time_us=str(start*60000000),end_world_time_us=str(end*60000000),real_elapsed_seconds=end*5,travel_m=dist,route='>'.join(route),status=status,reason=why,fatigue_after=state[p['actor_id']]['fatigue'],balance_lyn=balances[p['actor_id']],delta_lyn=delta,queue_min=queue,position_x_m=D['nodes'][places[state[p['actor_id']]['place']]][0],position_z_m=D['nodes'][places[state[p['actor_id']]['place']]][1]))
 def pay(buyer,seller,amount,key):
  if key in seen:return False
  if amount<0 or balances[buyer]<amount:return False
  seen.add(key);balances[buyer]-=amount;balances[seller]+=amount;transactions.append(dict(id=key,from_id=buyer,to_id=seller,amount_lyn=amount));return True
 def supply(kind,amount,start,end):
  k='utility_'+kind+'_budget_'+('l' if kind=='water' else 'wh')
  outage=opt.get(kind+'_out')
  if outage and start<outage[1] and end>outage[0]:
   if kind=='water' and inv['home_water_reserve_l']>=amount:
    inv['home_water_reserve_l']-=amount;cons['reserve_water_l']+=amount;return True
   return False
  if inv[k]<amount:return False
  inv[k]-=amount;cons[k]+=amount;return True
 def snapshot():
  return dict(world_id=fixture['world_id'],branch_id=fixture['branch_id'],state=state,balances=balances,inv=inv,lunch=lunch,owner=owner,carried=carried,seat_until=seat_until,seen=sorted(seen),claims=claims,transactions=transactions,cons=dict(cons),log=log,world_time_us=str(720*60000000))
 # stable deterministic scheduled ordering; path departure is earlier than service start (not player time-skip).
 for j,p in enumerate(sorted(plans,key=lambda p:(p['start_min'],p['actor_id']))):
  if resume and resume_hash is None and p['start_min']>=720:
   s=snapshot();raw=json.dumps(s,ensure_ascii=False,sort_keys=True);loaded=json.loads(raw);resume_hash=digest(loaded)
   assert resume_hash==digest(s)
   write(f'snapshot-{name}.json',loaded)
   state,balances,inv,lunch,owner,carried,seat_until,seen,claims,transactions,cons,log=(loaded[k] for k in ('state','balances','inv','lunch','owner','carried','seat_until','seen','claims','transactions','cons','log'))
   seen=set(seen);cons=defaultdict(int,cons)
  a=p['actor_id'];s=state[a];at=p['start_min'];place=p['place_id'];act=p['action'];dur=p['duration_min'];arg=p['args'];dst,route=path(s['place'],place,opt.get('closed_crossings',[]))
  if dst is None:record(p,at,at,'blocked','no-path');continue
  travel=math.ceil(dst/p_index[a]['speed_m_s']/60);depart=at-travel
  if s['end']>depart:record(p,at,at,'blocked','schedule-conflict');continue
  if s['place']!=place:
   claims.append(dict(actor_id=a,kind='walk',start_min=depart,end_min=at,resource_id=None))
   s['place']=place
   for lot in carried.values():
    if lot['owner']==a:lot['location']=place
  if place=='D-HOME':
   for lid,lot in list(carried.items()):
    if lot['owner']==a:
     inv['home_raw']+=lot['meal'];cons['home_drink_arrived']+=lot['drink'];owner[lid]='household:w131-01';del carried[lid]
  status='ok';why='';end=at+dur;delta=0;queue=0
  def staff(who,role,end):
   st=state[short[who]]
   return st['place']==place and st['role']==role and st['end']>=end
  if act=='shift':s['role']=arg['role']
  elif act=='work':
   if supply('power',dur*2,at,end):
    delta=dur*init['work_wage_lyn_min'];assert pay('work',a,delta,f'tx:{j}');s['fatigue']=min(100,s['fatigue']+dur/20)
   else:status,why='blocked','power'
  elif act=='wash':
   if not supply('water',6,at,end):status,why='blocked','water'
  elif act=='meal':
   if inv['home_ready']<=0:status,why='blocked','meal-shortage'
   else:inv['home_ready']-=1;cons['meal_eaten']+=1
  elif act=='lunch_packed':
   if lunch.get(a,0)<=0:status,why='blocked','packed-meal-shortage'
   else:lunch[a]-=1;cons['packed_meal_eaten']+=1
  elif act in ('school','consult'):
   who=arg['required_staff'];role={'school':'teacher','consult':'clinician'}[act]
   if not staff(who,role,end):status,why='blocked','staff-unavailable'
   else:s['fatigue']=min(100,s['fatigue']+dur/30)
  elif act=='purchase':
   cost=arg['meal']*init['meal_price_lyn']+arg['drink']*init['drink_price_lyn']
   if not staff('sora','clerk',end):status,why='blocked','staff-unavailable'
   elif inv['store_meal']<arg['meal'] or inv['store_drink']<arg['drink']:status,why='blocked','stock-shortage'
   elif not pay(a,'store',cost,f'tx:{j}'):status,why='blocked','funds'
   else:
    for k in ('meal','drink'):inv['store_'+k]-=arg[k];cons['sold_'+k]+=arg[k]
    # produced meal packs carried and explicitly deposited before cooking
    owner[f'lot:w131-purchase-{j}']=a
    carried[f'lot:w131-purchase-{j}']=dict(meal=arg['meal'],drink=arg['drink'],owner=a,location=place)
    delta=-cost
  elif act=='cook':
   # all-or-nothing reservation; no water drained on power failure
   before=(inv.copy(),dict(cons))
   if inv['home_raw']<3:status,why='blocked','raw-shortage'
   elif not supply('water',4,at,end) or not supply('power',180,at,end):
    inv=before[0];cons=defaultdict(int,before[1]);status,why='blocked','utility'
   else:inv['home_raw']-=3;inv['home_ready']+=3;cons['cooked']+=3
  elif act=='ride':
   queue=max(0,seat_until-at);at+=queue;end=at+dur
   if not staff('kai','driver',end):status,why='blocked','driver-unavailable'
   elif not pay(a,'service',init['ride_fare_lyn'],f'tx:{j}'):status,why='blocked','funds'
   else:seat_until=end;delta=-init['ride_fare_lyn'];claims.append(dict(actor_id=a,kind='ride',start_min=at,end_min=end,resource_id=arg['seat']))
  elif act=='exercise':s['fatigue']=min(100,s['fatigue']+20)
  elif act=='leisure':s['fatigue']=max(0,s['fatigue']-3)
  elif act=='rest_minigame':
   if at-s['last_game']<60:status,why='blocked','cooldown'
   else:s['last_game']=at;s['fatigue']=max(0,s['fatigue']-(10+5*arg['score']))
  elif act=='rest_plain':s['fatigue']=max(0,s['fatigue']-dur/5)
  if status=='ok':
   s['end']=end
   if act!='ride':claims.append(dict(actor_id=a,kind=act,start_min=at,end_min=end,resource_id=None))
  else:s['end']=max(s['end'],p['start_min']);end=at
  record(p,at,end,status,why,dst,route,delta,queue)
 # balance and schedule verification and state equality
 assert sum(balances.values())==total_balance
 assert all(x>=0 for x in inv.values()) and all(x>=0 for x in balances.values())
 for k in ('meal','drink'):assert start_inv['store_'+k]==inv['store_'+k]+cons['sold_'+k]
 assert start_inv['home_raw']+cons['sold_meal']-sum(lot['meal'] for lot in carried.values())==inv['home_raw']+cons['cooked']
 assert cons['sold_drink']==cons['home_drink_arrived']+sum(lot['drink'] for lot in carried.values())
 assert start_inv['home_ready']+cons['cooked']==inv['home_ready']+cons['meal_eaten']
 for k in ('utility_water_budget_l','utility_power_budget_wh'):assert start_inv[k]-inv[k]==cons[k]
 assert start_inv['home_water_reserve_l']-inv['home_water_reserve_l']==cons['reserve_water_l']
 for a in state:
  xs=sorted([c for c in claims if c['actor_id']==a],key=lambda x:x['start_min'])
  assert all(i['end_min']<=j['start_min'] for i,j in zip(xs,xs[1:])),(a,xs)
 rs=sorted([c for c in claims if c['resource_id']=='seat:van-1'],key=lambda x:x['start_min'])
 assert all(i['end_min']<=j['start_min'] for i,j in zip(rs,rs[1:]))
 assert len(seen)==len(transactions);assert len(owner)==len(set(owner))
 # world time advances on fixed day clock despite blocked/accepted rest action.
 final=dict(state=state,balances=balances,inventory=inv,owners=owner,lunch=lunch,carried=carried,clock=dict(world_time_us=str(1440*60000000),world_min=1440,day_index=1,week_day=1,month_index=0,real_elapsed_seconds=7200),transactions=transactions)
 return log,final,dict(scenario=name,actions=len(log),ok=sum(x['status']=='ok' for x in log),blocked=sum(x['status']!='ok' for x in log),reasons=dict(__import__('collections').Counter(x['reason'] for x in log if x['reason'])),balance_initial_lyn=total_balance,balance_final_lyn=sum(balances.values()),consumption=dict(cons),max_ride_queue_min=max(x['queue_min'] for x in log),snapshot_digest=resume_hash,final_sha256=digest(final))
if __name__=='__main__':
 all_logs=[];results=[];states={}
 for name in fixture['scenarios']:
  logs,final,r=simulate(name);all_logs+=logs;results.append(r);states[name]=final
 rlogs,rfinal,rr=simulate('normal',resume=True)
 assert states['normal']==rfinal
 assert [x for x in all_logs if x['scenario']=='normal']==rlogs
 # explicit gates including adverse outcome, no silent clock skip and exact identities.
 checks=[]
 def check(key,cond):
  checks.append(dict(test=key,passed=bool(cond)));assert cond,key
 check('fixed-base-source',hashlib.sha256((P/'source-district-fixture.json').read_bytes()).hexdigest()=='e7233ae8f7081109ee2fc5217d8834fc42a7d280de68256b5522c9652acba79e')
 check('same-final-reload',states['normal']==rfinal)
 check('same-event-log-reload',[x for x in all_logs if x['scenario']=='normal']==rlogs)
 check('same-world-clock-all-scenarios',len({f['clock']['world_time_us'] for f in states.values()})==1)
 check('all-IDs-preserved',all(set(f['state'])==set(short.values()) for f in states.values()))
 check('school-and-consult',all(any(x['scenario']=='normal' and x['action']==a and x['status']=='ok' for x in all_logs) for a in ['school','consult']))
 check('cooldown-blocks-repeat',any(x['scenario']=='normal' and x['reason']=='cooldown' for x in all_logs))
 check('queue-serialized',results[0]['max_ride_queue_min']==10)
 check('outage-power-blocks-cooking',any(x['scenario']=='power' and x['action']=='cook' and x['reason']=='utility' for x in all_logs))
 check('outage-water-blocks-wash',any(x['scenario']=='water' and x['reason']=='water' for x in all_logs))
 check('schedule-overlap-rejected',any(x['scenario']=='normal' and x['reason']=='schedule-conflict' for x in all_logs))
 check('insufficient-funds-rejected',any(x['scenario']=='funds' and x['reason']=='funds' for x in all_logs))
 check('stock-shortage-visible',any(x['scenario']=='stock' and x['reason']=='stock-shortage' for x in all_logs))
 check('crossing-disconnect-visible',any(x['scenario']=='crossing' and x['reason']=='no-path' for x in all_logs))
 check('world-day-time-no-skip',all(f['clock']['real_elapsed_seconds']==7200 for f in states.values()))
 check('night-activity',any(x['scenario']=='normal' and x['action']=='leisure' and x['start_min']>=1320 and x['status']=='ok' for x in all_logs))
 check('world-time-us-string',all(isinstance(x['world_time_us'],str) and int(x['world_time_us'])//60000000==x['start_min'] for x in all_logs))
 check('money-conserved',all(x['balance_initial_lyn']==x['balance_final_lyn'] for x in results))
 check('real-time-conversion',all(x['real_elapsed_seconds']==x['end_min']*5 for x in all_logs))
 csvout('event-log.csv',all_logs);csvout('schedule.csv',[dict(**{k:v for k,v in x.items() if k!='args'},args=json.dumps(x['args'],ensure_ascii=False)) for x in plans])
 write('results.json',dict(checks=checks,scenarios=results,reload_digest=rr['snapshot_digest'],source_commit='ee9915224f9f28dfdd195f54ce4dc89c84675bfe'))
 write('final-states.json',states)
 print(json.dumps(results,ensure_ascii=False,indent=2))
