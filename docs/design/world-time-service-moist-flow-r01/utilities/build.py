import json,math,hashlib,collections,heapq
from pathlib import Path
BASE=Path('.'); OUT=BASE/'w126-utilities'
def read(p): return json.load(open(p))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
sources=['w123-terrain/pilot-network.json','w125-operation/operation-scenarios.json','w126-access/pruned-3.0.json','w125-facilities/facility-candidates.json']
terrain=read(sources[0]);op=read(sources[1]);access=read(sources[2]);fdata=read(sources[3])
H=['N18-U04','N21-U05','N25-U02']
S=['normal','power-source-outage','water-source-outage','constrained','trunk-isolation','unknown']
dt=.25
def windows(flags):
 out=[]
 for i,x in enumerate(flags+[False]):
  if x and (i==0 or not flags[i-1]):start=i*15
  if not x and i and flags[i-1]:out.append([start,i*15])
 return out
def openat(z,t):return any(a<=t<b for a,b in z)
networks={}
for h in H:
 p=next(x for x in terrain['pilots'] if x['hub_id']==h)
 nodes={n['id']:n for n in p['nodes'] if n['valid_land_territory_catchment']}
 G=collections.defaultdict(dict)
 for e in p['edges']:
  a,b=e['from'],e['to']
  if a not in nodes or b not in nodes: continue
  if e['max_grade_Hstrict_pct']>100:continue
  G[a][b]=G[b][a]=dict(weight=max(.01,e['length_m']),id=e['id'])
 pa=next(x for x in access['pilots'] if x['hub_id']==h and x['terrain']=='Hstrict')
 for d in pa['new_nodes']:
  if d.get('role')!='STATION_DOCK':continue
  a=d['terminal_id'];b=d['id'];nodes[b]=d
  na=nodes[a];w=math.dist([na['x_m'],na['y_m'],na['z_Hstrict_m']],[d['x_m'],d['y_m'],d['z_Hstrict_m']])
  G[a][b]=G[b][a]=dict(weight=w,id='W126-DOCK:'+b)
 root='HISTORIC'
 def xyz(n):
  z=nodes[n];return [z['x_m'],z['y_m'],z['z_Hstrict_m']]
 # Gravity-independent utility routing: utility corridor candidate, not road or trench design.
 tree={root:[root]};dist={root:0.};queue=[(0.,root)]
 while queue:
  d,a=heapq.heappop(queue)
  if d!=dist[a]:continue
  for b,e in G[a].items():
   d2=d+e['weight']
   if d2<dist.get(b,float('inf')):
    dist[b]=d2;tree[b]=tree[a]+[b];heapq.heappush(queue,(d2,b))
 loads=[]
 if h!='N25-U02':
  r=next(x for x in op['results'] if x['hub_id']==h and x['scenario']=='candidate_100pct_upper')
  for x in r['facilities']:
   if (x['kw'] or 0)<=0 and (x['water_l_day'] or 0)<=0:continue
   loads.append(dict(kind='facility',id=x['facility_id'],node_id=x['node'],role=x['role'],kw=x['kw'],water_l_day=x['water_l_day'],opening_min=x['opening_min'],persons_h=x['persons_h'],concurrent=x['concurrent']))
 pa=next(x for x in access['pilots'] if x['hub_id']==h and x['terrain']=='Hstrict')
 terminals={}
 for e in pa['added_edges']:
  if e['kind']!='inclined_lift':continue
  loads.append(dict(kind='lift',id=e['id'],node_id=e['from'],other_node_id=e['to'],terminal_node_ids=[e['original_from'],e['original_to']],role='LIFT',kw=e['parameters']['hypothetical_total_peak_power_kW'],water_l_day=0.,opening_min=[[300,1380]],persons_h=e['provisional_persons_per_hour'],concurrent=None))
  for n in [e['original_from'],e['original_to']]:terminals.setdefault(n,[]).append(e['id'])
 for n,ids in terminals.items():
  loads.append(dict(kind='terminal',id='TERMINAL:'+n,node_id=n,role='TERMINAL',kw=.5,water_l_day=0.,opening_min=[[300,1380]],member_lift_ids=ids,persons_h=None,concurrent=None))
 segment={}
 for l in loads:
  ends=[l['node_id']]+([l['other_node_id']] if l['kind']=='lift' else [])
  l['routes']=[];l['route_valid']=all(n in tree for n in ends)
  if not l['route_valid']:continue
  for n in ends:
   path=tree[n];keys=[]
   for a,b in zip(path,path[1:]):
    k=a+'>'+b;keys.append(k)
    if k not in segment:
     pa,pb=xyz(a),xyz(b);span=math.dist(pa,pb)
     segment[k]=dict(id=k,source_edge_id=G[a][b]['id'],from_node=a,to_node=b,points_xyz_m=[pa,pb],length_m=span,uphill_m=max(0,pb[2]-pa[2]),model=('W126 distinct dock utility branch candidate, exact routing unknown' if G[a][b]['id'].startswith('W126-DOCK:') else 'Hstrict terrain chord, 100m synthetic grid; exact trench/cable/rights/pressure/elevation profile unknown'),electrical_capacity_kw=0,water_capacity_l_h=0)
   l['routes'].append(dict(endpoint=n,segment_ids=keys,path_length_m=sum(segment[k]['length_m'] for k in keys)))
  mins=sum(b-a for a,b in l['opening_min'])
  l['water_l_h']=l['water_l_day']*60/mins if mins else 0
 # branch sized to connected candidate coincident loads plus 20%; source loss & pumping charged separately
 for l in loads:
  if not l['route_valid']:continue
  for rr in l['routes']:
   for k in rr['segment_ids']:
    segment[k]['electrical_capacity_kw']+=l['kw']/len(l['routes'])*1.2
    segment[k]['water_capacity_l_h']+=l['water_l_h']*1.2/len(l['routes'])
 Lkw=sum(l['kw'] for l in loads if l['kind']!='terminal');water=sum(l['water_l_day'] for l in loads)
 fullkw=sum(l['kw'] for l in loads);terminal_kw=fullkw-Lkw
 # Power not produced in model; whole external allocated connection explicitly hypothetical. Water storage filled by hypothetical pre-day input.
 networks[h]=dict(source_node=root,source_xyz_m=xyz(root),loads=loads,segments=list(segment.values()),base_connected_kw=Lkw,station_equipment_kw=terminal_kw,water_l_day=water,power_source_capacity_kw=1.15*fullkw,water_supply_capacity_l_h=water/12,water_storage_capacity_l=water*.5,water_initial_l=water*.25,notes='Utility-only facility subset; residential and industrial background utility loads excluded, source capacity must be additional reserved load. Electric loss candidate 0.5%/km and water loss candidate 1%/km. A separate 10m delivery head is pumped for all water; positive uphill per segment added, no downhill recovery; not actual hydraulic simulation.')
def simulate(h,N,sc):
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
   if any(pflows[k]+v>seg[k]['electrical_capacity_kw']+1e-7 for k,v in ps.items()):reasons['branch_power']+=1;continue
   if any(wflows[k]+v>seg[k]['water_capacity_l_h']+1e-7 for k,v in ws.items()):reasons['branch_water']+=1;continue
   enabled.add(i);usedp+=psource;usedw+=wf;delw+=w;lossw+=wf-w;lossp+=lp;pump+=pp
   for k,v in ps.items():pflows[k]+=v
   for k,v in ws.items():wflows[k]+=v
  water_store-=usedw
  for l in L:flags[l['id']].append(l['id'] in enabled)
  timestamps.append(dict(start_min=t,end_min=t+15,power_source_capacity_kw=pc,water_source_capacity_l_h=wc,power_source_draw_kw=usedp,equipment_power_kw=usedp-lossp-pump,power_loss_kw=lossp,pumping_kw=pump,water_source_in_l=water_supply,water_delivered_l=delw,water_loss_l=lossw,water_storage_end_l=water_store,branch_power_kw=dict(pflows),branch_water_l_h=dict(wflows),enabled_ids=sorted(enabled),blocked_reasons=dict(reasons)))
 row=dict(hub_id=h,scenario_id=sc,facilities=[],lifts=[],terminals=[],slots=timestamps,isolated_trunk_id=trunk if sc=='trunk-isolation' else None,water_initial_l=initial,water_final_l=water_store,water_storage_capacity_l=N['water_storage_capacity_l'])
 for l in L:
  obj=dict(facility_id=l['id'],edge_id=l['id'],node_id=l['node_id'],utility_windows_min=windows(flags[l['id']]),opening_min=l['opening_min'],conditional_persons_h=l['persons_h'],conditional_concurrent=l['concurrent'],actual_utility_verified=False,route_valid=l['route_valid'])
  row[{'facility':'facilities','lift':'lifts','terminal':'terminals'}[l['kind']]].append(obj)
 row['daily_totals']=dict(power_source_kwh=sum(x['power_source_draw_kw']*dt for x in timestamps),water_source_l=sum(x['water_source_in_l'] for x in timestamps),water_delivered_l=sum(x['water_delivered_l'] for x in timestamps),water_loss_l=sum(x['water_loss_l'] for x in timestamps))
 return row
result=dict(status='conditional synthetic allocation, no actual supply/connection/hydraulic operation certified',slot_min=15,source_sha256={s:sha(s) for s in sources},network=networks,scenarios=[dict(scenario_id=sc,hubs=[simulate(h,networks[h],sc) for h in H]) for sc in S],notes='Utility-only gate, combine with staffing and physical access. Terminal standby .5kW per W126 shared terminal node, shared once; lift connected equipment draw split between endpoints; source pump charged per delivery, storage inflow treated delivered to tank at pre-pressurized boundary. No residential/industrial background supplies or ownership verified. Unknown gate deliberately closed.')
(OUT/'utility-scenarios.json').write_text(json.dumps(result,separators=(',',':'),ensure_ascii=False))
for h,n in networks.items():print(h,len(n['loads']),len(n['segments']),n['base_connected_kw'],n['station_equipment_kw'],n['water_l_day'],[x['id'] for x in n['loads'] if not x['route_valid']])
for s in result['scenarios']:
 print(s['scenario_id'],[(h['hub_id'],len([f for f in h['facilities'] if f['utility_windows_min']]),len([f for f in h['lifts']if f['utility_windows_min']]),round(h['water_final_l'])) for h in s['hubs']])
