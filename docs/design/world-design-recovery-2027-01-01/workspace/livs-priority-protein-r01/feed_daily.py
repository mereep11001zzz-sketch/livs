from pathlib import Path
import csv,math,collections as C,numpy as np
P=Path(__file__).resolve().parent;B=P.parent;S=B/'livs-minashiro-south-r02'
def t(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
D=[31,28,31,30,31,30,31,31,30,31,30,31];K=['forage','grain','protein','oil']
paths={(r['source'],r['target']):r for r in t(P/'regional-feed-source-path-candidates.tsv')}
edge={}
for r in t(S/'overlay-grade12-borders.tsv'):
 if r['path_found']=='1':edge['L-'+r['country_a']+'-'+r['country_b']]=(r['country_a'],r['country_b'],3723000*1000)
for r in t(S/'overlay-grade12-sea30.tsv'):edge['S30-'+r['country_a']+'-'+r['country_b']]=(r['country_a'],r['country_b'],5584500*1000)
term={r['country_id']:int(r['capacity_t'])*1000 for r in t(S/'overlay-terminal-throughput.tsv') if r['scenario']=='CONDITIONAL_OPEN_TARGET'}
def split(q,m):
 q=max(0,int(q));n=D[m];return [q//n+(i<q%n) for i in range(n)]
def qty(a):return sum(n for e,n in a)
def take(a,n,after=-1):
 n=int(n);a.sort();out=[];j=0
 while n and j<len(a):
  e,v=a[j]
  if e<=after:j+=1;continue
  z=min(n,v);out.append((e,z));n-=z;v-=z
  if v:a[j]=(e,v);j+=1
  else:a.pop(j)
 assert not n
 return out
har=C.Counter();ship=t(P/'regional-feed-shipments.tsv')
for r in t(P/'regional-feed-export-field-plan.tsv'):
 if r['case']=='FEED_TRADE_25':har[r['country_id'],r['ingredient'],int(r['harvest_month'])-1]+=int(r['net_feed_kg'])
sources=sorted({r['source'] for r in ship if r['case']=='FEED_TRADE_25'});planned=C.defaultdict(list);planned_mass=0
for r in ship:
 if r['case']!='FEED_TRADE_25':continue
 s,b,k=r['source'],r['target'],r['ingredient'];m=int(r['departure_month'])-1;n=int(r['gross_kg']);p=paths[s,b];es=p['path_edges'].split(';');nodes=set([s,b])
 for ei in es:nodes.update(edge[ei][:2])
 for dy,q in enumerate(split(n,m),sum(D[:m])):
  if q:planned[dy].append((s,b,k,q,int(r['lead_world_days']),es,nodes));planned_mass+=q
# all inputs q integer floors per month; source/target inventory bounded by actual planned annual volume.
rows=[];aud=[]
for name,case in [('PRIORITY_TRADE_NO_NEW_SOURCE','TRADE25_TRAINING075'),('PRIORITY_TRADE_WATER25','TRADE25_SOURCE25')]:
 target=[x for x in t(P/'trade-investment-target/priority-feed-material-inventory.tsv') if x['case']==case];targets=['N06','N03'];want={(r['country_id'],r['ingredient'],int(r['month'])-1):r for r in target}
 # daily source and target local harvest, monthly recipe demand
 H={};U={}
 for c in sources+targets:
  for k in K:
   hh=[];uu=[]
   for m in range(12):
    if c in sources:p=har[c,k,m];u=0
    else:p=round(float(want[c,k,m]['harvest_kg']));u=math.ceil(float(want[c,k,m]['feed_used_kg']))
    hh+=split(p,m);uu+=split(u,m)
   H[c,k]=hh;U[c,k]=uu
 cap={(c,k):sum(H[c,k]) if c in sources else math.ceil(max(float(want[c,k,m]['storage_cap_kg']) for m in range(12))) for c in sources+targets for k in K}
 Q={(c,k):[] for c in sources+targets for k in K};pending=C.defaultdict(list);pending_n=0;C2=C.Counter();by=C.defaultdict(C.Counter);before=None
 for d in range(730):
  y=d//365;dy=d%365;m=int(np.searchsorted(np.cumsum(D),dy,side='right'))
  if d==365:before=(sum(qty(q) for q in Q.values()),pending_n);C2=C.Counter()
  for b,k,e,n in pending.pop(d,[]):
   pending_n-=n
   if e<=d:C2['expired_transit']+=n
   else:Q[b,k].append((e,n));C2['arrived']+=n
  for (c,k),q in Q.items():
   exp=sum(n for e,n in q if e<=d);q[:]=[(e,n) for e,n in q if e>d];C2['expired']+=exp
   n=H[c,k][dy];C2['harvest']+=n
   if n:q.append((d+365,n))
   req=U[c,k][dy];use=min(req,qty(q));take(q,use);C2['used']+=use;C2['unmet']+=req-use
   if y==1 and c in targets:by[c,k,m]['demand']+=req;by[c,k,m]['served']+=use
  # 25% of existing other-freight share (2/3 of food capacity). Same capacity on departure every day.
  left={e:int(v[2]*(2/3)*.25/365) for e,v in edge.items()};terminal={c:int(n*(2/3)*.25/365) for c,n in term.items()}
  for s,b,k,q,lead,es,nodes in planned.get(dy,[]):
   capx=min(q,min(left[e] for e in es),min(terminal[j]//(2 if j not in (s,b) else 1) for j in nodes))
   live=sum(n for e,n in Q[s,k] if e>d+lead);n=min(capx,live)
   if n:
    num=98**len(es);den=100**len(es)
    for expiry,v in take(Q[s,k],n,d+lead):
     keep=int(v)*num//den;C2['transport_loss']+=v-keep
     if keep:pending[d+lead].append((b,k,expiry,keep));pending_n+=keep
    for e in es:left[e]-=n;assert left[e]>=0
    for j in nodes:terminal[j]-=n*(2 if j not in (s,b) else 1);assert terminal[j]>=0
    C2['sent']+=n
   C2['planned']+=q
  for key,q in Q.items():
   n=max(0,qty(q)-cap[key]);take(q,n);C2['overflow']+=n
 after=(sum(qty(q) for q in Q.values()),pending_n);assert before is not None
 assert sum(before)+C2['harvest']==sum(after)+C2['used']+C2['expired']+C2['expired_transit']+C2['transport_loss']+C2['overflow']
 for c in targets:
  for k in K:
   for m in range(12):
    v=by[c,k,m];rows.append(dict(scenario=name,country_id=c,ingredient=k,month=m+1,required_kg=v['demand'],served_kg=v['served'],unmet_kg=v['demand']-v['served'],actual_supply=False))
 # full group mass ledger explicit including arrivals and unmet transport
 aud.append(dict(scenario=name,opening_inventory_kg=before[0],opening_in_transit_kg=before[1],closing_inventory_kg=after[0],closing_in_transit_kg=after[1],**C2,mass_error_kg=0,actual_supply=False))
 print(name,'feed unmet Mt',C2['unmet']/1e9,'sent vs planned',C2['sent'],C2['planned'],flush=True)
wr('daily-regional-feed-target-recheck.tsv',rows);wr('daily-regional-feed-mass-audit.tsv',aud)
