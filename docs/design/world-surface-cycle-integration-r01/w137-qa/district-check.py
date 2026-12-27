D=ROOT/'w137-district'
if (D/'results.json').exists() and (D/'ledger.csv.gz').exists():
 dj=read(D/'results.json');dl=rows(D/'ledger.csv.gz');days=rows(D/'daily.csv');res=rows(D/'reservations.csv.gz');fac=rows(D/'facilities.csv')
 for fn,hsh in dj['source_sha256'].items():
  candidates=[ROOT/'w136-district'/fn,ROOT/'w135-district'/fn,ROOT/'w135-food'/fn,ROOT/'w136-food'/fn,ROOT/'w137-food'/fn,ROOT/'w135-root'/fn,ROOT/'w134-root'/fn];ck('district fixed input '+fn,any(p.is_file() and sha(p)==hsh for p in candidates))
 ck('district no actual assignment',dj['actual_capacity'] is None and dj['actual_district_country_id'] is None)
 ck('district exact world clock',all(int(r['world_us'])==(int(r['day'])*1440+int(r['minute']))*60000000 for r in dl),len(dl))
 for x in dj['summary']:
  name=x['scenario'];cfg=dj['scenario_inputs'][name];n='district '+name;reserve=cfg.get('reserve',False);horizon=int(cfg.get('horizon',56));ll=[r for r in dl if r['scenario']==name];dd=sorted([r for r in days if r['scenario']==name],key=lambda r:int(r['day']));rr=[r for r in res if r['scenario']==name]
  ck(n+' continuous day range',list(map(lambda r:int(r['day']),dd))==list(range(horizon)))
  st=collections.Counter({('GRID','power'):horizon*2500,('DEPOT','meal_equiv'):96 if reserve else 48,('DEPOT','drink'):24 if reserve else 12,('D-STORE','meal_equiv'):24,('D-STORE','drink'):9,('D-HOME','meal_equiv'):8,('D-SERVICE','meal_equiv'):16,('TANK','water'):cfg.get('initial_tank_l',600 if reserve else 200),('CABINET','power'):cfg.get('initial_cabinet_wh',7500 if reserve else 2500)})
  for k,(m,w) in enumerate(cfg['quotas']):st[f'FUTURE:{k}','meal_equiv']=m;st[f'FUTURE:{k}','water']=w;st[f'FUTURE:{k}','drink']=cfg.get('quarter_drink_caps',[54]*4)[k%len(cfg.get('quarter_drink_caps',[54]*4))]
  for k,q in enumerate(cfg.get('road_water_caps_l',[])):st[f'FUTURE_ROAD:{k}','water']=q
  if 'cereal_caps_g' in cfg:
   for k,q in enumerate(cfg['cereal_caps_g']):st[f'FUTURE:{k}','cereal_g']=q
   st['DEPOT','cereal_g']=cfg.get('initial_cereal_g',0)
  for k,(g,pl,rl) in enumerate(cfg.get('physical_daily_inputs',[])):st[f'FUTURE_DAY:{k}','cereal_g']=g;st[f'FUTURE_DAY:{k}','water']=pl;st[f'FUTURE_DAY_ROAD:{k}','water']=rl
  bad=[];orders=set();lots=collections.Counter()
  for k in range(horizon//14):
   for u,q in [('meal',cfg['quotas'][k][0]),('drink',cfg.get('quarter_drink_caps',[54]*4)[k%len(cfg.get('quarter_drink_caps',[54]*4))])]:lots[(f'FUTURE:{k}',f'init:FUTURE:{k}:{u}')]=q
  for node,u,q in [('DEPOT','meal',96 if reserve else 48),('DEPOT','drink',24 if reserve else 12),('D-STORE','meal',24),('D-STORE','drink',9),('D-HOME','raw',3),('D-HOME','ready',3),('D-HOME','packed',2),('D-SERVICE','meal',16)]:lots[node,'init:'+node+':'+u]=q
  if 'cereal_caps_g' in cfg:
   for k,q in enumerate(cfg['cereal_caps_g']):lots[(f'FUTURE:{k}',f'init:FUTURE:{k}:cereal_g')]=q
   lots['DEPOT','init:DEPOT:cereal_g']=cfg.get('initial_cereal_g',0)
  for k,(g,pl,rl) in enumerate(cfg.get('physical_daily_inputs',[])):lots[(f'FUTURE_DAY:{k}',f'init:FUTURE_DAY:{k}:cereal_g')]=g
  logday=collections.defaultdict(list)
  for r in ll:logday[int(r['day'])].append(r)
  for d in range(horizon):
   day=dd[d];ddlogs=sorted(logday[d],key=lambda r:int(r['world_us']))
   for r in ddlogs:
    if r['status']!='ok':continue
    src=r['source'];dst=r['destination'];u=r['unit'];q=int(r['quantity'])
    if src.startswith(('FUTURE_DAY:','FUTURE_DAY_ROAD:')) and q>0 and (r['action']!='daily-regional-input-release' or src not in (f'FUTURE_DAY:{d}',f'FUTURE_DAY_ROAD:{d}')):bad.append('future daily source early')
    if src.startswith(('FUTURE:','FUTURE_ROAD:')) and q>0 and (r['action'] not in ('season-quota-release','season-road-water-release') or d%14 or src not in (f'FUTURE:{d//14}',f'FUTURE_ROAD:{d//14}')):bad.append('future source early')
    if r['action']=='order-completed':
     if r['actor'] in orders:bad.append('duplicate order')
     orders.add(r['actor'])
    st[src,u]-=q;st[dst,u]+=q
    if st[src,u]<0:bad.append(('resource negative',src,u,st[src,u]))
    if q and u in ('meal_equiv','drink','cereal_g'):
     pieces=[p.rsplit('=',1) for p in r['lot_ids'].split(';') if p]
     if sum(int(a[1]) for a in pieces)!=q:bad.append('lot sum')
     for lid,z in pieces:
      z=int(z);lots[src,lid]-=z;lots[dst,lid]+=z
      if lots[src,lid]<0:bad.append(('lot negative',src,lid,lots[src,lid]))
   for key,node,u in [('external_meals','EXTERNAL','meal_equiv'),('pipe_water_remaining_l','PIPE','water'),('store_meals','D-STORE','meal_equiv'),('depot_meals','DEPOT','meal_equiv'),('tank_l','TANK','water'),('cabinet_wh','CABINET','power'),('depot_cereal_g','DEPOT','cereal_g'),('external_cereal_g','EXTERNAL','cereal_g'),('tanker_water_remaining_l','TANKER_SOURCE','water')]:ck(n+' day '+str(d)+' '+key,st[node,u]==int(day[key]))
   ck(n+' day '+str(d)+' home aggregate',st['D-HOME','meal_equiv']==sum(int(day[k]) for k in ['home_raw','home_ready','home_packed']))
   ck(n+' day '+str(d)+' plan tally',sum(r['status']=='ok' for r in ddlogs if r['action'] in ('planned-meal','planned-packed'))==int(day['meal_planned_ok']) and sum(r['status']=='blocked' for r in ddlogs if r['action'] in ('planned-meal','planned-packed'))==int(day['planned_meal_blocked']))
  ck(n+' all season boundary stocks and queue',all(all(curr['opening_'+k]==prev[k] for k in ['depot_meals','tank_l','cabinet_wh','home_raw','home_ready','home_packed','depot_cereal_g','external_cereal_g','external_meals','pipe_water_remaining_l']) and curr['opening_queue_ids']==prev['pending_order_ids'] and curr['opening_cereal_ids']==prev['pending_cereal_ids'] and curr['opening_tanker_water_remaining_l']==prev['tanker_water_remaining_l'] for prev,curr in zip(dd,dd[1:]) if int(curr['day'])%14==0))
  ck(n+' chronological resource and lineage replay',not bad,bad[:10])
  ck(n+' final resource totals',all(sum(q for (node,u),q in st.items() if u==unit and node!='CONSUMED')==x['end'][unit] and st['CONSUMED',unit]==x['consumed'].get(unit,0) and x['initial'][unit]==x['end'][unit]+x['consumed'].get(unit,0) for unit in x['initial']))
  if (D/'vehicles.csv').exists():
   veh=[r for r in rows(D/'vehicles.csv') if r['scenario']==name]
   ck(n+' unique vehicles',len({r['vehicle_id'] for r in veh})==len(veh))
   for d in range(horizon):
    v=[r for r in veh if int(r['day'])==d];day=dd[d];closed=d in cfg.get('road_days',[])
    pri=0 if closed else cfg.get('daily_primary_freight_slots',2);backup=cfg.get('daily_backup_freight_slots',0) if closed and d in cfg.get('backup_cargo_days',[]) else 0
    ck(n+' day '+str(d)+' integer vehicles',len(v)<=pri+backup and sum(r['route']=='primary' for r in v)<=pri and sum(r['route']=='backup' for r in v)<=backup and all(0<int(r['quantity'])<=int(r['capacity']) and r['actual_capacity']=='' for r in v))
    gg=[r for r in logday[d] if r['status']=='ok']
    for kind,action,u in [('meal','road-delivery','meal_equiv'),('cereal','cereal-delivery','cereal_g'),('water','tanker-input','water')]:
     ck(n+' day '+str(d)+' vehicle cargo '+kind,sum(int(r['quantity']) for r in v if r['kind']==kind)==sum(int(r['quantity']) for r in gg if r['action']==action and r['unit']==u))
  ck(n+' reservation identities',len(set(r['reservation_id'] for r in rr))==len(rr) and all(r['status'] in ('blocked','fulfilled','cancelled','unexecuted','observed','original_blocked','partial_reassigned') for r in rr),dict(collections.Counter(r['status'] for r in rr)))

if (D/'clinical-cases.csv').exists():
 cases=rows(D/'clinical-cases.csv');events=rows(D/'clinical-events.csv');stf=rows(D/'staff-intervals.csv')
 rmap={(r['scenario'],r['reservation_id']):r for r in res}
 for x in dj['summary']:
  name=x['scenario'];cfg=dj['scenario_inputs'][name];ll=[r for r in dl if r['scenario']==name];cc=[r for r in cases if r['scenario']==name];e=[r for r in events if r['scenario']==name];ss=[r for r in stf if r['scenario']==name];h=int(cfg.get('horizon',56))
  ck('clinic '+name+' unique original request IDs',len(cc)==h and len(set(r['request_id'] for r in cc))==len(cc))
  ck('clinic '+name+' initial and eventual tally',sum(r['initial']=='fulfilled' for r in cc)==x['same_day_consult_ok'] and sum(r['initial']=='blocked' for r in cc)==x['consult_original_failed'] and sum(r['eventual']=='rebooked_fulfilled' for r in cc)==x['consult_rebooked'] and sum(r['eventual'] not in ('fulfilled','rebooked_fulfilled') for r in cc)==x['consult_eventual_unserved'])
  for q in cc:
   r=rmap[name,q['request_id']]
   ck('clinic '+name+' '+q['request_id']+' patient / original reservation unchanged',r['actor']==q['patient_id'] and r['action']=='consult' and int(r['day'])==int(q['day']) and r['status']==q['initial'])
   if q['eventual']=='rebooked_fulfilled':
    qe=[r for r in e if r['request_id']==q['request_id'] and r['kind']=='rebook' and r['status']=='fulfilled']
    ck('clinic '+name+' '+q['request_id']+' rebook causal linkage',len(qe)==1 and int(q['actual_service_day'])>=int(q['day']) and int(q['wait_days'])==int(q['actual_service_day'])-int(q['day']) and q['initial']=='blocked' and cfg.get('clinic_rebook_consent',False))
    log=[r for r in ll if int(r['day'])==int(q['actual_service_day']) and int(r['minute'])==int(q['actual_service_min']) and r['action']=='consult_rebook_water' and r['status']=='ok' and r['actor']==q['patient_id']]
    ck('clinic '+name+' '+q['request_id']+' rebook water 5L from actual ledger',len(log)==1 and int(log[0]['quantity'])==5)
  ck('clinic '+name+' distinct rebook slots',len(set((q['actual_service_day'],q['actual_service_min']) for q in cc if q['eventual']=='rebooked_fulfilled'))==sum(q['eventual']=='rebooked_fulfilled' for q in cc))
  # Overlap of same worker at distinct workplaces cannot be silently permitted.
  by=collections.defaultdict(list)
  for r in ss:by[(r['day'],r['actor'])].append(r)
  bad=[]
  for k,v in by.items():
   for i,a in enumerate(v):
    for b in v[i+1:]:
     if a['workplace']!=b['workplace'] and min(int(a['end']),int(b['end']))>max(int(a['start']),int(b['start'])):bad.append(k)
  ck('clinic '+name+' staff interval overlap across different workplaces absent',not bad,bad[:5])
 pending('district credential actual qualification, permissions, real appointment/route','simulated continuity and rebooking; no real-world facility/service capacity or game acceptance')
if (D/'regional-daily-mapping.csv').exists():
 F=ROOT/'w137-food';d=rows(F/'daily.csv.gz' if (F/'daily.csv.gz').exists() else F/'daily.csv');mp={(x['scenario'],int(x['day'])-1):x for x in d if x['country_id']=='P147'}
 bad=[]
 for q in rows(D/'regional-daily-mapping.csv'):
  r=mp[q['regional_scenario'],int(q['world_day'])];fr=(float(r['cereal_import_t'])+float(r['cereal_harvest_t']))/float(r['cereal_demand_t']);wa=float(r['gross_household_water_served_m3'])/float(r['gross_household_water_demand_m3']);rs=1. if int(r['water_trucks'])>0 else 0.
  if not(abs(fr-float(q['grain_input_fraction']))<1e-10 and abs(wa-float(q['gross_life_water_served_fraction']))<1e-10 and abs(3200*min(1,max(0,float(r['cereal_consumed_t'])/float(r['cereal_demand_t'])))-int(q['district_grain_input_g']))<=1 and abs(200*wa-int(q['district_pipe_water_l'])-int(q['district_road_water_l']))<=1):bad.append((q['regional_scenario'],q['world_day']))
 ck('district W137 daily regional input mapping',not bad,{'bad_count':len(bad),'sample':bad[:5]})
 pending('district regional served fraction not actual rights','regional gross served ratio used only hypothetical source budget; no physical district relationship.')
