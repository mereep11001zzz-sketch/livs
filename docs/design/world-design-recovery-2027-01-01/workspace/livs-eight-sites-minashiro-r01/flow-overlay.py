from pathlib import Path
import csv,json,hashlib,collections as C,math
from fractions import Fraction as F
P=Path(__file__).resolve().parent;B=P.parent
def t(p):return list(csv.DictReader((B/p).open(encoding='utf-8-sig'),delimiter='\t'))
def l(p):return list(csv.DictReader((P/p).open(),delimiter='\t'))
def wr(p,r):
 with (P/p).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(r[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(r)
def bp(n,b):return n*b//10000
class Dinic:
 def __init__(self,n):self.g=[[] for _ in range(n)]
 def add(self,a,b,k):
  p=[b,k,len(self.g[b]),k];q=[a,0,len(self.g[a]),0];self.g[a].append(p);self.g[b].append(q);return p
 def go(self,s,t):
  total=0
  while True:
   level=[-1]*len(self.g);level[s]=0;q=C.deque([s])
   while q:
    u=q.popleft()
    for v,c,rev,orig in self.g[u]:
     if c and level[v]<0:level[v]=level[u]+1;q.append(v)
   if level[t]<0:return total
   cur=[0]*len(self.g)
   def dfs(u,m):
    if u==t:return m
    while cur[u]<len(self.g[u]):
     e=self.g[u][cur[u]];v,c,rev,orig=e
     if c and level[v]==level[u]+1:
      got=dfs(v,min(m,c))
      if got:e[1]-=got;self.g[v][rev][1]+=got;return got
     cur[u]+=1
    return 0
   while True:
    v=dfs(s,10**30)
    if not v:break
    total+=v
 def used(self,e):return e[3]-e[1]
S=json.loads((B/'livs-production-logistics-r01/physical-profiles.json').read_text());old=[x for x in t('livs-production-logistics-r01/3540-food-commodity-production.tsv') if x['scenario']=='TARGET'];G=t('livs-economy-r01/177-country-economy-candidates.tsv');U={x['country_id'] for x in l('8-site-proposals.tsv')}
CODES=sorted(x['country_id'] for x in G);N=len(CODES);node={c:i for i,c in enumerate(CODES)}
foodbase={(x['country_id'],x['commodity']):(math.ceil(F(int(x['demand_kg']),1000)),int(x['net_food_kg'])//1000) for x in old}
workers={x['country_id']:int(x['workers']) for x in t('livs-economy-r01/6903-sector-employment-candidates.tsv') if x['scenario']=='HIGH' and x['sector']=='LOG'}
assert len(foodbase)==177*5 and len(workers)==177 and len(U)==8
# Keep all prior TARGET material/workforce/food production assumptions. No production credited for the 8 newly opened hypothetical anchors.
# Compare conditional opening with 6/4 shared cargo and a more constrained capacity fixture.
cases=[('CONDITIONAL_OPEN_TARGET',True,10000),('CONDITIONAL_HALF_THROUGHPUT',True,5000)]
flows=[];ends=[];routes=[];tr=[];terms=[]
for sc,op,capacity_factor in cases:
 # prior TARGET annual truck 1000/day*20t*365*.85, sea 2*15000t*365*.85, 60% food share.
 edges={}
 for e in l('overlay-grade12-borders.tsv'):
  if e['path_found']!='1':continue
  a,b=e['country_a'],e['country_b'];key='L-'+a+'-'+b;cap=bp(bp(bp(1000*20*365,8500),6000),capacity_factor)
  edges[key]=[a,b,'land',cap,cap,float(e['distance_km'])]
 for e in l('overlay-grade12-sea30.tsv'):
  a,b=e['country_a'],e['country_b'];key='S30-'+a+'-'+b;cap=bp(bp(bp(2*15000*365,8500),6000),capacity_factor)
  dist=sum(float(e[k]) for k in ['sea_distance_km','land_feeder_a_km','land_feeder_b_km','coast_interface_km'])
  edges[key]=[a,b,'sea',cap,cap,dist]
 caps={c:bp(bp(bp(workers[c],2000)*1500,6000),capacity_factor) for c in CODES};cap0=caps.copy()
 for k in S['logistics']['food_priority']:
  loss=S['food'][k]['transport_loss_bp']
  net={c:foodbase[c,k] for c in CODES}
  for c in U:net[c]=(net[c][0],0)
  supply={c:max(0,p-d) for c,(d,p) in net.items()};need={c:max(0,d-p) for c,(d,p) in net.items()}
  gross={c:math.ceil(F(n*10000,10000-loss)) for c,n in need.items()}
  st=2*N;en=st+1;mx=Dinic(2*N+2);np={};se={};te={};eh={}
  for c,i in node.items():
   np[c]=mx.add(2*i,2*i+1,caps[c]);se[c]=mx.add(st,2*i,supply[c]);te[c]=mx.add(2*i+1,en,gross[c])
  for id,(a,b,mode,cap,left,dist) in sorted(edges.items()):
   if left:eh[id]=(mx.add(2*node[a]+1,2*node[b],left),mx.add(2*node[b]+1,2*node[a],left))
  shipped=mx.go(st,en);inc=C.Counter();out=C.Counter()
  for id,(a,b,mode,cap,left,dist) in edges.items():
   if id not in eh:continue
   ab,ba=map(mx.used,eh[id])
   n=abs(ab-ba)
   if not n:continue
   start,finish=(a,b) if ab>ba else (b,a)
   assert n<=left;edges[id][4]-=n;inc[finish]+=n;out[start]+=n
   flows.append(dict(scenario=sc,commodity=k,edge_id=id,from_country=start,to_country=finish,mode=mode,shipment_t=n,edge_remaining_t=edges[id][4],shape_km=dist,actual_shipment=False))
  injected=arrived=delivered=unmet=0
  for c in CODES:
   s=mx.used(se[c]);g=mx.used(te[c]);u=mx.used(np[c]);assert u<=caps[c];caps[c]-=u;assert inc[c]+s==out[c]+g
   z=min(need[c],bp(g,10000-loss));m=need[c]-z
   ends.append(dict(scenario=sc,commodity=k,country_id=c,local_demand_t=net[c][0],operating_local_output_proxy_t=net[c][1],export_t=s,gross_arrival_t=g,net_arrival_t=z,transfer_loss_t=g-z,unmet_t=m,unshipped_exportable_t=supply[c]-s,terminal_used_t=u,terminal_remaining_t=caps[c],new_eight_anchor=c in U,actual_delivery=False))
   injected+=s;arrived+=g;delivered+=z;unmet+=m
  assert shipped==injected==arrived
  tr.append(dict(scenario=sc,commodity=k,domestic_deficit_t=sum(need.values()),available_export_t=sum(supply.values()),gross_shipped_t=shipped,net_delivered_t=delivered,unmet_t=unmet))
 for i,(a,b,m,cap,left,d) in sorted(edges.items()):routes.append(dict(scenario=sc,edge_id=i,country_a=a,country_b=b,mode=m,capacity_t=cap,used_t=cap-left,remaining_t=left,distance_km=d,actual_route=False))
 for c in CODES:terms.append(dict(scenario=sc,country_id=c,capacity_t=cap0[c],used_t=cap0[c]-caps[c],remaining_t=caps[c],actual_terminal=False))
wr('overlay-food-flows.tsv',flows);wr('177-country-overlay-food-outcomes.tsv',ends);wr('overlay-route-capacity.tsv',routes);wr('overlay-terminal-throughput.tsv',terms);wr('overlay-commodity-summary.tsv',tr)
eight=[]
for sc,_,_ in cases:
 for c in sorted(U):
  r=[x for x in ends if x['scenario']==sc and x['country_id']==c];assert len(r)==5
  direct=[x for x in flows if x['scenario']==sc and x['to_country']==c]
  modes=C.Counter()
  for x in direct:modes[x['mode']]+=x['shipment_t']
  gross=sum(x['gross_arrival_t'] for x in r);net=sum(x['net_arrival_t'] for x in r);d=sum(x['local_demand_t'] for x in r);m=sum(x['unmet_t'] for x in r)
  eight.append(dict(scenario=sc,country_id=c,annual_food_demand_t=d,local_operating_supply_proxy_t=0,net_arrival_t=net,gross_arrival_t=gross,unmet_t=m,land_inbound_edge_t=modes['land'],sea_inbound_edge_t=modes['sea'],average_20t_truck_equivalent_loads_per_world_day=round(gross/365/20,6),average_15000t_ship_equivalent_loads_per_world_day=round(gross/365/15000,6),actual_delivery=False))
wr('16-eight-country-food-recheck.tsv',eight)
audit={'world_countries':177,'conditional_opening_8_only':True,'N08_land_delta_applied':False,'scenario_cases':len(cases),'outcome_rows':len(ends),'flow_scenarios':{}}
for sc,_,_ in cases:
 r=[x for x in ends if x['scenario']==sc];e=[x for x in eight if x['scenario']==sc];q=[x for x in routes if x['scenario']==sc];audit['flow_scenarios'][sc]=dict(global_unmet_t=sum(x['unmet_t'] for x in r),global_unmet_countries=len({x['country_id'] for x in r if x['unmet_t']>0}),eight_unmet_t=sum(x['unmet_t'] for x in e),eight_unmet_countries=sum(x['unmet_t']>0 for x in e),eight_net_arrival_t=sum(x['net_arrival_t'] for x in e),used_edges=sum(x['used_t']>0 for x in q),candidate_edges=len(q),actual_delivery_verified=False)
audit['land_paths_new_count']=sum(x['path_found']=='1' for x in l('overlay-grade12-borders.tsv'));audit['sea30_paths_new_count']=len(l('overlay-grade12-sea30.tsv'));audit['actual_food_output_eight']=0
(P/'overlay-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n');print(json.dumps(audit,ensure_ascii=False,indent=2))
