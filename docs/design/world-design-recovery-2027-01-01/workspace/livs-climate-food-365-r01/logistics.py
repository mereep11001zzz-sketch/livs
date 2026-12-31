from pathlib import Path
import csv,json,collections as C,math,numpy as np
P=Path(__file__).resolve().parent;B=P.parent
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
sdir=B/'livs-minashiro-south-r02';S=json.loads((B/'livs-production-logistics-r01/physical-profiles.json').read_text());K=S['logistics']['food_priority'];foods=S['food'];days=[31,28,31,30,31,30,31,31,30,31,30,31];CODES=sorted(x['country_id'] for x in read(B/'livs-economy-r01/177-country-economy-candidates.tsv'));N=len(CODES);idx={c:i for i,c in enumerate(CODES)}
class Dinic:
 def __init__(self,n):self.g=[[] for _ in range(n)]
 def add(self,a,b,k):
  p=[b,k,len(self.g[b]),k];q=[a,0,len(self.g[a]),0];self.g[a].append(p);self.g[b].append(q);return p
 def go(self,s,t):
  total=0
  while True:
   lv=[-1]*len(self.g);lv[s]=0;q=C.deque([s])
   while q:
    u=q.popleft()
    for v,c,rev,o in self.g[u]:
     if c and lv[v]<0:lv[v]=lv[u]+1;q.append(v)
   if lv[t]<0:return total
   pos=[0]*len(self.g)
   def dfs(u,m):
    if u==t:return m
    while pos[u]<len(self.g[u]):
     e=self.g[u][pos[u]];v,c,rev,o=e
     if c and lv[v]==lv[u]+1:
      g=dfs(v,min(m,c))
      if g:e[1]-=g;self.g[v][rev][1]+=g;return g
     pos[u]+=1
    return 0
   while True:
    x=dfs(s,10**30)
    if not x:break
    total+=x
 def used(self,e):return e[3]-e[1]
# Existing topology and finite nominal throughput. No new roads inferred, all permissions conditional.
edges=[]
for e in read(sdir/'overlay-grade12-borders.tsv'):
 if e['path_found']=='1':
  a,b=idx[e['country_a']],idx[e['country_b']]
  edges.append(('L-'+e['country_a']+'-'+e['country_b'],a,b,3723000*1000,float(e['distance_km'])/70+.5))
for e in read(sdir/'overlay-grade12-sea30.tsv'):
 a,b=idx[e['country_a']],idx[e['country_b']]
 hrs=(float(e['land_feeder_a_km'])+float(e['land_feeder_b_km']))/70+(float(e['sea_distance_km'])+float(e['coast_interface_km']))/25+1
 edges.append(('S30-'+e['country_a']+'-'+e['country_b'],a,b,5584500*1000,hrs))
edges.sort();assert len(edges)==583
caps={idx[r['country_id']]:int(r['capacity_t'])*1000 for r in read(sdir/'overlay-terminal-throughput.tsv') if r['scenario']=='CONDITIONAL_OPEN_TARGET'}
source=read(P/'monthly-food-harvest.tsv')
def day_split(q,n):
 q=int(q);b=q//n;extra=q%n;return np.array([b+(i<extra) for i in range(n)],np.int64)
dailies={}
for sc in ['NORMAL','DRY_HOT','WET_COOL']:
 A=np.zeros((len(K),N,365),np.int64);D=A.copy()
 for r in source:
  if r['scenario']!=sc:continue
  m=int(r['month'])-1;a=sum(days[:m]);b=a+days[m];i=K.index(r['commodity']);j=idx[r['country_id']]
  A[i,j,a:b]=day_split(r['net_harvest_kg'],days[m]);D[i,j,a:b]=day_split(r['demand_kg'],days[m])
 dailies[sc]=(A,D)
# No actual cold-chain shelf life known; these design assumptions are explicit separate from storage volume.
shelf={'staple':365,'pulse':365,'oil':240,'animal':14,'produce':21}
scenarios=[('NORMAL_BASE','NORMAL',1.,1.),('DRY_HOT_BASE','DRY_HOT',1.,1.),('WET_COOL_BASE','WET_COOL',1.,1.),('NORMAL_HALF_FREIGHT','NORMAL',.5,1.),('NORMAL_MORE_STORAGE','NORMAL',1.,1.0)]
yearrows=[];weekrows=[];overs=[];audit=[];pathstat=[]
def remove(q,need):
 # Batch original expiry retained during movement. FIFO by expiry.
 q.sort(key=lambda t:t[0]);out=[]
 while need>0 and q:
  exp,qty=q[0];take=min(need,qty);out.append((exp,take));need-=take;qty-=take
  if qty:q[0]=(exp,qty)
  else:q.pop(0)
 assert need==0
 return out
def total(q):return sum(x[1] for x in q)
def route_plan(supply,need,left,terminal):
 st=2*N;en=st+1;mx=Dinic(en+1);npf={};se={};te={};eh={}
 for j in range(N):
  npf[j]=mx.add(2*j,2*j+1,terminal[j]);se[j]=mx.add(st,2*j,supply[j]);te[j]=mx.add(2*j+1,en,need[j])
 for k,(_,a,b,_,_) in enumerate(edges):
  if left[k]>0:eh[k]=(mx.add(2*a+1,2*b,left[k]),mx.add(2*b+1,2*a,left[k]))
 shipped=mx.go(st,en)
 # Decompose actual directed flow into source/destination paths. Cancel opposite edge flow first.
 graph=C.defaultdict(list);edge_used={};sources={j:mx.used(se[j]) for j in range(N)};sinks={j:mx.used(te[j]) for j in range(N)}
 for k,(ab,ba) in eh.items():
  x=mx.used(ab);y=mx.used(ba);n=x-y
  if n:
   _,a,b,_,_=edges[k];u,v=(a,b) if n>0 else (b,a);edge_used[(u,v,k)]=abs(n);graph[u].append((v,k))
 paths=[];used_edges=C.Counter();used_nodes=C.Counter()
 for j in range(N):
  pending=sources[j]
  while pending:
   q=C.deque([j]);parent={j:None};end=None
   while q:
    u=q.popleft()
    if sinks[u]>0:end=u;break
    for v,k in graph[u]:
     if edge_used[u,v,k] and v not in parent:parent[v]=(u,k);q.append(v)
   assert end is not None
   chain=[];u=end
   while u!=j:
    v,k=parent[u];chain.append((v,u,k));u=v
   assert chain
   n=min(pending,sinks[end],min(edge_used[u,v,k] for u,v,k in chain))
   for u,v,k in chain:edge_used[u,v,k]-=n;used_edges[k]+=n;used_nodes[u]+=n
   used_nodes[end]+=n;pending-=n;sinks[end]-=n
   hrs=sum(edges[k][4] for _,_,k in chain);lead=max(1,math.ceil(hrs/(185/60)))
   paths.append((j,end,n,lead,len(chain)))
 assert sum(n for _,_,n,_,_ in paths)==shipped and not any(sinks.values())
 for k,n in used_edges.items():assert n<=left[k];left[k]-=n
 for j,n in used_nodes.items():assert n<=terminal[j];terminal[j]-=n
 return paths
for label,sc,factor,_ in scenarios:
 print('case',label,flush=True);A,D=dailies[sc]
 store_days=np.array([foods[k]['storage_days'] for k in K])
 if label=='NORMAL_MORE_STORAGE':store_days=np.array([120 if k in ('staple','pulse','oil') else 14 for k in K])
 # storage cap by baseline domestic demand and reserve duration. Expanded warehouse not automatically qualified.
 stor=np.ceil(D.sum(2)*store_days[:,None]/365).astype(np.int64)
 Q=[[[] for _ in range(N)] for _ in K];pending=C.defaultdict(list);expected=np.zeros((len(K),N),np.int64)
 # harvest, consumption, expiry, overflow, transit loss, delivery, export, actual arrival before storage
 count={n:np.zeros((len(K),N),np.int64) for n in ['production','demand','consumed','unmet','expired','overflow','travel_expired','transport_loss','sent','received']}
 week_unmet=C.Counter();week_prod=C.Counter();week_loss=C.Counter();before_stock=before_transit=0;maxlead=0;routecount=0
 baseline=0
 for d in range(730):
  yr=d//365;dy=d%365;w=dy//7
  if d==365:
   before_stock=sum(total(q) for r in Q for q in r);before_transit=sum(qty for packets in pending.values() for _,_,_,qty in packets)
   for v in count.values():v.fill(0)
  # Arrival and spoil before local consumption. No transit renewal of expiry.
  for i,j,exp,qty in pending.pop(d,[]):
   expected[i,j]-=qty;assert expected[i,j]>=0
   if exp<=d:count['travel_expired'][i,j]+=qty
   else:Q[i][j].append((exp,qty));count['received'][i,j]+=qty
  for i,k in enumerate(K):
   for j in range(N):
    q=Q[i][j];expired=sum(v for e,v in q if e<=d);Q[i][j]=q=[(e,v) for e,v in q if e>d];count['expired'][i,j]+=expired
    a=int(A[i,j,dy]);de=int(D[i,j,dy]);count['production'][i,j]+=a;count['demand'][i,j]+=de
    if a:q.append((d+shelf[k],a))
    used=min(de,total(q))
    if used:remove(q,used)
    count['consumed'][i,j]+=used;count['unmet'][i,j]+=de-used
    if yr==1:week_unmet[w,k]+=de-used;week_prod[w,k]+=a;week_loss[w,k]+=expired
  # Weekly dispatch batch. Physical freight arrival is delayed by actual mapped shape + transfer handling; no teleport.
  if dy%7==0:
   horizon=list(range(dy+1,dy+15));horizon=[v%365 for v in horizon];period=min(7,365-dy)
   left=[int(e[3]*factor*period/365) for e in edges];terminal=[int(caps[j]*factor*period/365) for j in range(N)]
   for i,k in enumerate(K):
    qs=[total(q) for q in Q[i]]
    futureD=D[i][:,horizon].sum(1);futureA=A[i][:,horizon].sum(1)
    # keep reserve for 14 days net local consumption, import toward a 4-day reserve.
    minlocal=np.maximum(0,futureD-futureA)
    reserve=np.minimum(stor[i],np.ceil(D[i].sum(1)*4/365).astype(np.int64))
    supply=[max(0,qs[j]-int(minlocal[j])-int(reserve[j])) for j in range(N)]
    short=[max(0,int(minlocal[j])+int(reserve[j])-qs[j]-int(expected[i,j])) for j in range(N)]
    loss=int(foods[k]['transport_loss_bp']);need=[math.ceil(n*10000/(10000-loss)) for n in short]
    if not sum(supply) or not sum(need):continue
    for a,b,n,lead,edgecount in route_plan(supply,need,left,terminal):
     batches=remove(Q[i][a],n);count['sent'][i,a]+=n;maxlead=max(maxlead,lead);routecount+=1
     # Transfer loss is inherited one end-to-end assumption, not per edge; arrival lifetime retains harvest date.
     for exp,qty in batches:
      keep=qty*(10000-loss)//10000;count['transport_loss'][i,b]+=qty-keep
      if keep:pending[d+lead].append((i,b,exp,keep));expected[i,b]+=keep
     if yr==1:pathstat.append(dict(scenario=label,week=w+1,commodity=k,source=CODES[a],destination=CODES[b],gross_kg=n,lead_days=lead,path_edges=edgecount,actual_route=False))
  # finite storage cap: discard overflow separately, oldest lots first consumed/dispatched, surplus overflow removed.
  for i,k in enumerate(K):
   for j in range(N):
    excess=max(0,total(Q[i][j])-int(stor[i,j]))
    if excess:remove(Q[i][j],excess);count['overflow'][i,j]+=excess
    if yr==1:week_loss[w,k]+=excess
 after_stock=sum(total(q) for r in Q for q in r);after_transit=sum(qty for packets in pending.values() for _,_,_,qty in packets)
 assert after_transit==int(expected.sum())
 n={k:int(v.sum()) for k,v in count.items()}
 # World mass conservation across warehouses and freight queues; delivered/dispatch are internal movements.
 lhs=before_stock+before_transit+n['production'];rhs=after_stock+after_transit+n['consumed']+n['expired']+n['overflow']+n['travel_expired']+n['transport_loss']
 assert lhs==rhs,(label,lhs,rhs)
 assert n['demand']==n['consumed']+n['unmet']
 for i,k in enumerate(K):
  for j,c in enumerate(CODES):
   yearrows.append(dict(scenario=label,country_id=c,commodity=k,**{n+'_kg':int(v[i,j]) for n,v in count.items()},closing_stock_kg=total(Q[i][j]),closing_in_transit_kg=int(expected[i,j]),warehouse_limit_kg=int(stor[i,j]),actual_delivery=False))
 for w in range(53):
  for k in K:weekrows.append(dict(scenario=label,week=w+1,days=min(7,365-w*7),commodity=k,harvest_kg=week_prod[w,k],unmet_kg=week_unmet[w,k],local_expiry_overflow_kg=week_loss[w,k]))
 result=dict(scenario=label,climate=sc,**n,opening_stock_kg=before_stock,opening_transit_kg=before_transit,closing_stock_kg=after_stock,closing_transit_kg=after_transit,mass_balance_error_kg=lhs-rhs,countries_unmet=int(np.sum(count['unmet'].sum(0)>0)),countries_unmet_over_1pct=int(np.sum(count['unmet'].sum(0)>count['demand'].sum(0)*.01)),maximum_route_lead_world_days=maxlead,route_dispatch_batches_two_years=routecount,actual_delivery=False)
 audit.append(result);print(result,flush=True)
wr('country-food-logistics-year2.tsv',yearrows);wr('world-week-food-logistics.tsv',weekrows);wr('food-dispatch-path-summary.tsv',pathstat);wr('scenario-audit.tsv',audit)
(P/'logistics-audit.json').write_text(json.dumps(audit,indent=2))
