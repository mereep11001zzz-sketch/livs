import collections
dt=.25
def windows(flags):
 out=[]
 for i,x in enumerate(flags+[False]):
  if x and (i==0 or not flags[i-1]):start=i*15
  if not x and i and flags[i-1]:out.append([start,i*15])
 return out
def openat(z,t):return any(a<=t<b for a,b in z)
def simulate(h,N,sc,clinic_reserve=False):
 L=N['loads'];seg={x['id']:x for x in N['segments']}
 flags={l['id']:[] for l in L}; timestamps=[];water_store=N['water_initial_l'];initial=water_store
 roots=[s for s in seg.values() if s['from_node']==N['source_node']]
 trunk=max(roots,key=lambda s:s['electrical_capacity_kw'])['id'] if roots else None
 priority={'CLINIC':0,'TERMINAL':1,'LIFT':2,'SCHOOL':3,'SHOP':4,'WORK':5}
 for step in range(96):
  t=step*15
  pc=N['power_source_capacity_kw'];wc=N['water_supply_capacity_l_h']
  # constrained scenario is explicitly resource limit, not actual external network
  if sc=='constrained':pc*=.45;wc*=.4
  if sc=='power-source-outage' and 540<=t<720:pc=0
  if sc=='water-source-outage' and 480<=t<1020:wc=0
  if sc=='unknown':pc=wc=0
  if sc=='unknown' and step==0:water_store=initial=0.
  # Water supply is possible only when source electricity available (candidate pump), inflow limited to tank free space plus consumption.
  water_supply=0 if pc<=0 else min(wc*dt,max(0,N['water_storage_capacity_l']-water_store))
  water_store+=water_supply
  usedp=usedw=delw=lossw=lossp=pump=0.;pflows=collections.defaultdict(float);wflows=collections.defaultdict(float)
  enabled=set();reasons=collections.Counter()
  # Reactive reserve: once source is unavailable, preserve enough existing tank water
  # for every remaining clinic slot today; no assumed forecast of restoration.
  reserve=0.
  if clinic_reserve and sc=='water-source-outage' and wc<=0 and pc>0:
   for x in L:
    if x['role']!='CLINIC' or not x['route_valid']:continue
    length=sum(r['path_length_m'] for r in x['routes'])/len(x['routes'])
    reserve+=sum(openat(x['opening_min'],future) for future in range(t+15,1440,15))*x['water_l_h']*dt*(1+.01*length/1000)
  for l in sorted(L,key=lambda x:(priority[x['role']],x['id'])):
   i=l['id']
   if not openat(l['opening_min'],t):reasons['closed_hours']+=1;continue
   if not l['route_valid']:reasons['route_missing']+=1;continue
   if l['kind']=='lift' and any('TERMINAL:'+n not in enabled for n in l['terminal_node_ids']):reasons['terminal_power']+=1;continue
   if sc=='trunk-isolation' and 540<=t<900 and any(trunk in rr['segment_ids'] for rr in l['routes']):reasons['isolated_trunk']+=1;continue
   # use conservative building peak continuously in open windows; facility admitted atomically
   length=sum(r['path_length_m'] for r in l['routes'])/len(l['routes'])
   power=l['kw'];w=l['water_l_h']*dt
   wf=w*(1+.01*length/1000)
   head=10+sum(seg[k]['uphill_m'] for rr in l['routes'] for k in rr['segment_ids'])/len(l['routes'])
   pp=wf*9.81*head/(.65*3600000*dt) # L ~= kg, kWh
   lp=(power+pp)*.005*length/1000
   psource=power+pp+lp
   ps=collections.Counter();ws=collections.Counter()
   for rr in l['routes']:
    for k in rr['segment_ids']:
     ps[k]+=psource/len(l['routes']); ws[k]+=wf/dt/len(l['routes'])
   if usedp+psource>pc+1e-7:reasons['source_power']+=1;continue
   if usedw+wf>water_store+1e-7:reasons['water_storage']+=1;continue
   if reserve>0 and l['role']!='CLINIC' and wf>0 and usedw+wf+reserve>water_store+1e-7:
    reasons['clinic_future_reserve']+=1;continue
   if any(pflows[k]+v>seg[k]['electrical_capacity_kw']+1e-7 for k,v in ps.items()):reasons['branch_power']+=1;continue
   if any(wflows[k]+v>seg[k]['water_capacity_l_h']+1e-7 for k,v in ws.items()):reasons['branch_water']+=1;continue
   enabled.add(i);usedp+=psource;usedw+=wf;delw+=w;lossw+=wf-w;lossp+=lp;pump+=pp
   for k,v in ps.items():pflows[k]+=v
   for k,v in ws.items():wflows[k]+=v
  water_store-=usedw
  for l in L:flags[l['id']].append(l['id'] in enabled)
  timestamps.append(dict(start_min=t,end_min=t+15,power_source_capacity_kw=pc,water_source_capacity_l_h=wc,power_source_draw_kw=usedp,equipment_power_kw=usedp-lossp-pump,power_loss_kw=lossp,pumping_kw=pump,water_source_in_l=water_supply,water_delivered_l=delw,water_loss_l=lossw,water_storage_end_l=water_store,branch_power_kw=dict(pflows),branch_water_l_h=dict(wflows),enabled_ids=sorted(enabled),blocked_reasons=dict(reasons)))
  if clinic_reserve:
   timestamps[-1]['clinic_future_reserve_target_l']=reserve
 row=dict(hub_id=h,scenario_id=sc,facilities=[],lifts=[],terminals=[],slots=timestamps,isolated_trunk_id=trunk if sc=='trunk-isolation' else None,water_initial_l=initial,water_final_l=water_store,water_storage_capacity_l=N['water_storage_capacity_l'])
 for l in L:
  obj=dict(facility_id=l['id'],edge_id=l['id'],node_id=l['node_id'],utility_windows_min=windows(flags[l['id']]),opening_min=l['opening_min'],conditional_persons_h=l['persons_h'],conditional_concurrent=l['concurrent'],actual_utility_verified=False,route_valid=l['route_valid'])
  row[{'facility':'facilities','lift':'lifts','terminal':'terminals'}[l['kind']]].append(obj)
 row['daily_totals']=dict(power_source_kwh=sum(x['power_source_draw_kw']*dt for x in timestamps),water_source_l=sum(x['water_source_in_l'] for x in timestamps),water_delivered_l=sum(x['water_delivered_l'] for x in timestamps),water_loss_l=sum(x['water_loss_l'] for x in timestamps))
 return row
