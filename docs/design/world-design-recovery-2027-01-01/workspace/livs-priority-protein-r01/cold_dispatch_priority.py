from pathlib import Path
import csv,json,math,collections as C,numpy as np,sys
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
P=Path(__file__).resolve().parent;B=P.parent;ROOT=B/'livs-agri-redesign-r01';I=ROOT/'monthly-fresh-optimized';R=B/'livs-climate-food-365-r01';S=B/'livs-minashiro-south-r02';PR=B/'livs-production-logistics-r01'
ONLY=sys.argv[1] if len(sys.argv)>1 else None;DIET='--planned-diet' in sys.argv;OUT=P/('case-'+ONLY+('-PLANNED_DIET' if DIET else '')) if ONLY else P;OUT.mkdir(exist_ok=True)
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def wr(n,rs):
 with (OUT/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
profiles=json.loads((PR/'physical-profiles.json').read_text());K=profiles['logistics']['food_priority'];F=profiles['food'];DAYS=[31,28,31,30,31,30,31,31,30,31,30,31];codes=sorted(r['country_id'] for r in read(B/'livs-economy-r01/177-country-economy-candidates.tsv'));N=len(codes);idx={c:i for i,c in enumerate(codes)}
# retain all parallel land and sea paths in graph; primary shortest path and capacity-weighted alternative, tied deterministically.
E=[]
for r in read(S/'overlay-grade12-borders.tsv'):
 if r['path_found']=='1':E.append(('L-'+r['country_a']+'-'+r['country_b'],idx[r['country_a']],idx[r['country_b']],3723000000,float(r['distance_km'])/70+.5))
for r in read(S/'overlay-grade12-sea30.tsv'):
 h=(float(r['land_feeder_a_km'])+float(r['land_feeder_b_km']))/70+(float(r['sea_distance_km'])+float(r['coast_interface_km']))/25+1
 E.append(('S30-'+r['country_a']+'-'+r['country_b'],idx[r['country_a']],idx[r['country_b']],5584500000,h))
E.sort();assert len(E)==583
term=np.array([next(int(r['capacity_t'])*1000 for r in read(S/'overlay-terminal-throughput.tsv') if r['scenario']=='CONDITIONAL_OPEN_TARGET' and r['country_id']==c) for c in codes],dtype=np.int64)
def make_paths(weight):
 best={}
 for i,(_,a,b,cap,h) in enumerate(E):
  w=weight(cap,h)
  for x,y in ((a,b),(b,a)):
   if (x,y) not in best or w<best[x,y][0]:best[x,y]=(w,i)
 W=csr_matrix(([v[0] for v in best.values()],([k[0] for k in best],[k[1] for k in best])),shape=(N,N))
 _,pred=dijkstra(W,return_predecessors=True,directed=False);out={}
 for a in range(N):
  for b in range(N):
   if a==b or pred[a,b]<0:continue
   j=b;path=[];nodes=[b]
   while j!=a:
    prev=int(pred[a,j]);path.append(best[prev,j][1]);j=prev;nodes.append(j)
   hrs=sum(E[e][4] for e in path);lead=max(1,math.ceil(hrs/(185/60)));out[a,b]=(tuple(reversed(path)),tuple(reversed(nodes)),lead,hrs)
 return out
p1=make_paths(lambda c,h:h);p2=make_paths(lambda c,h:h+12*(3723000000/c));p3=make_paths(lambda c,h:h+20)
paths={}
for ab,p in p1.items():
 pp=[p]
 for pm in (p2,p3):
  if ab in pm and pm[ab][0] not in [v[0] for v in pp]:pp.append(pm[ab])
 paths[ab]=sorted(pp,key=lambda v:(v[2],v[3],v[0]))
supply_order={b:sorted((a for a in range(N) if (a,b) in paths),key=lambda a:(paths[a,b][0][2],paths[a,b][0][3],a)) for b in range(N)}
# Exact day distributions, integer mass.
def load(arr,sc):
 A=np.zeros((len(K),N,365),np.int64);D=A.copy()
 for r in arr:
  if r['scenario']!=sc:continue
  m=int(r['month'])-1;st=sum(DAYS[:m]);en=st+DAYS[m];i=K.index(r['commodity']);j=idx[r['country_id']]
  for grid,col in [(A,'net_harvest_kg'),(D,'demand_kg')]:
   q=int(r[col]);grid[i,j,st:en]=q//DAYS[m];grid[i,j,st:st+q%DAYS[m]]+=1
 return A,D
old=read(R/'monthly-food-harvest.tsv');new=read(I/'monthly-food-harvest.tsv');dry=read(ROOT/'fixed-normal-plan-dry-harvest.tsv')
data={'OLD':load(old,'NORMAL'),'NEW':load(new,'NORMAL'),'DRY_FIXED':load(dry,'DRY_FIXED_NORMAL'),'DRY_REOPT':load(new,'DRY_HOT')}
shelf={'staple':365,'pulse':365,'oil':240,'animal':14,'produce':21};processlife={'animal':180,'produce':120};processfrac={'animal':.30,'produce':.25}
workers={idx[r['country_id']]:int(r['workers']) for r in read(B/'livs-economy-r01/6903-sector-employment-candidates.tsv') if r['scenario']=='HIGH' and r['sector']=='FOOD'}
wplan={(r['scenario'],idx[r['country_id']],int(r['month'])-1):float(r['overflow_m3']) for r in read(I/'monthly-land-water-feed-plan.tsv')}
# Storage targets are scenario-specific design limits; not installed warehouses.
REPLAY={(r['scenario'],r['country_id'],int(r['month'])-1):r for r in read(P/'priority-world-animal-replay-input.tsv')};FF={}
for r in read(P/'daily-regional-feed-target-recheck.tsv'):
 key=(r['scenario'],r['country_id'],int(r['month'])-1);q=int(r['required_kg']);v=int(r['served_kg'])/q if q else 1.;FF[key]=min(FF.get(key,1.),v)
cold_rows=read(P/'monthly-animal-cold-plan.tsv');cold_routes=read(P/'monthly-animal-cold-routes.tsv');cplan={(r['scenario'],idx[r['country_id']],int(r['month'])-1):r for r in cold_rows}
scenarios=[(r['scenario'],'NEW',True,True) for r in read(P/'cold-planning-summary.tsv') if ONLY is None or r['scenario']==ONLY]
# Keep non-animal freight exactly from prior plan. Animal fresh/frozen shipment paths are the revised monthly plan.
base_routes=[r for r in read(I/'annual-flow-ceiling.tsv') if r['commodity']!='animal'];edge_index={r[0]:i for i,r in enumerate(E)}
def route_setup(name):
 planned=C.defaultdict(list);planned_out=np.zeros((len(K),N,365),np.int64);fresh_out_daily=np.zeros((N,365),np.int64)
 rows=[(K.index(r['commodity']),idx[r['from_country']],idx[r['to_country']],edge_index[r['edge']],int(r['departure_month']),math.floor(float(r['gross_t'])*1000),-1) for r in base_routes]
 rows.extend((K.index('animal'),idx[r['from_country']],idx[r['to_country']],edge_index[r['edge']],int(r['departure_month']),int(r['gross_kg']),0 if r['kind']=='fresh' else 1) for r in cold_routes if r['scenario']==name)
 for i,a,b,e,m,n,kind in rows:
  start=sum(DAYS[:m-1]) if m else 0;size=DAYS[m-1] if m else 365
  for day in range(start,start+size):
   q=n//size+(day-start<n%size)
   if q:
    planned[day].append((i,a,b,e,q,kind));planned_out[i,a,day]+=q
    if K[i]=='animal' and kind==0:fresh_out_daily[a,day]+=q
 for day,rr in planned.items():rr.sort(key=lambda x:((0 if K[x[0]]=='animal' else 1 if K[x[0]]=='produce' else 2+x[0]),E[x[3]][4],x[2],x[1]))
 return planned,planned_out,fresh_out_daily
# Reserve non-animal planned usage monthly on every edge/terminal, independently recalculate frozen share.
edge_reserved=C.Counter();term_reserved=C.Counter();BSTART=np.r_[0,np.cumsum(DAYS)[:-1]]
for r in base_routes:
 e=edge_index[r['edge']];a=idx[r['from_country']];b=idx[r['to_country']];m=int(r['departure_month']);q=float(r['gross_t'])*1000
 if m:
  lead=max(1,math.ceil(E[e][4]/(185/60)));dd=(np.arange(BSTART[m-1],BSTART[m-1]+DAYS[m-1])+lead)%365
  fr=np.bincount(np.searchsorted(np.cumsum(DAYS),dd,side='right'),minlength=12)/DAYS[m-1];edge_reserved[e,m-1]+=q;term_reserved[a,m-1]+=q
  for j,v in enumerate(fr):term_reserved[b,j]+=q*v
 else:
  for j,days in enumerate(DAYS):edge_reserved[e,j]+=q*days/365;term_reserved[a,j]+=q*days/365;term_reserved[b,j]+=q*days/365

aud=[];yearrows=[];weekly=[];preserv=[];shiprows=[];stockrows=[];coldmetrics=[]
def qty(q,typ=None):return sum(n for e,n,t in q if typ is None or t==typ)
def take(q,n,typ=None,alive_after=None):
 # first-expiring qualified batches; return (expiry,quantity,type); preserve original expiry on transport.
 out=[];n=int(n);q.sort(key=lambda x:(x[0],x[2]));j=0
 while n and j<len(q):
  exp,v,t=q[j];v=int(v)
  if (typ is None or t==typ) and (alive_after is None or exp>alive_after):
   u=min(v,n);n-=u;out.append((exp,u,t));v-=u
   if v:q[j]=(exp,v,t);j+=1
   else:q.pop(j)
  else:j+=1
 assert n==0
 return out
def cyclic_gap(prod,dem):
 # max deficit over any <=365 day interval, computed on monthly bins; conservative 180d limit applied separately.
 z=np.array([int(dem[sum(DAYS[:m]):sum(DAYS[:m+1])].sum()-prod[sum(DAYS[:m]):sum(DAYS[:m+1])].sum()) for m in range(12)])
 best=0
 for s in range(12):
  for length in range(1,13):best=max(best,int(sum(z[(s+j)%12] for j in range(length))))
 return best
for name,source,seasonal,process in scenarios:
 print('case',name,flush=True);A,D=data[source];A=A.copy();D=D.copy();planned,planned_out,fresh_out_daily=route_setup(name)
 ai=K.index('animal');accept=float(cplan[name,0,0]['cold_acceptance']);coldshare=float(cplan[name,0,0]['cold_capacity_share']);workerfrac=float(cplan[name,0,0]['worker_fraction']);processfrac['animal']=accept
 for j in range(N):
  for m in range(12):
   a=BSTART[m];n=DAYS[m];q=int(cplan[name,j,m]['new_animal_food_kg']);r=REPLAY[name,codes[j],m];f=FF.get((name,codes[j],m),1.);liv=int(r['revised_livestock_water_feed_constrained_net_kg']);q-=liv-math.floor(liv*f);A[ai,j,a:a+n]=q//n;A[ai,j,a:a+q%n]+=1

 store=np.ceil(D.sum(2)*np.array([F[k]['storage_days'] for k in K])[:,None]/365).astype(np.int64);pstore=np.zeros_like(store)
 if seasonal:
  for i,k in enumerate(K):
   for j in range(N):
    ad=int(D[i,j].sum());ap=int(A[i,j].sum())
    if k in ('staple','pulse','oil'):
     # Full cycle inventory sized from the peak contiguous harvest surplus, assuming annual domestic use plus planned exports.
     use=max(ad,ap);net=A[i,j]-np.array([use//365+(day<use%365) for day in range(365)],dtype=np.int64)
     # Max circular contiguous surplus <=365 days. Compute using monthly net totals, also weekly harvest intra-month peaks bounded by 7 days.
     zm=np.array([net[sum(DAYS[:m]):sum(DAYS[:m+1])].sum() for m in range(12)])
     peak=max(0,max(int(sum(zm[(a+m)%12] for m in range(l))) for a in range(12) for l in range(1,13)))
     base=int(math.ceil(ad*30/365));store[i,j]=max(store[i,j],peak+base+int(A[i,j].max()*7))
    else:
     store[i,j]=max(store[i,j],math.ceil(ad*14/365)+math.ceil(ap*7/365))
     if process:pstore[i,j]=int(cplan[name,j,0]['frozen_warehouse_cap_kg']) if k=='animal' else math.ceil(ad*processfrac[k]*90/365+ap*15/365)
 for i,k in enumerate(K):
  for j,c in enumerate(codes):stockrows.append(dict(scenario=name+('_PLANNED_DIET' if DIET else ''),country_id=c,commodity=k,warehouse_fresh_dry_kg=int(store[i,j]),warehouse_preserved_kg=int(pstore[i,j]),gross_warehouse_m3=round((store[i,j]+pstore[i,j])/float(F[k]['bulk_kg_m3'])/.65,3),actual_warehouse=False))
 Q=[[[] for j in range(N)] for k in K];pending=C.defaultdict(list);exp_pending=np.zeros((len(K),N,2),np.int64);processing=C.defaultdict(list)
 count={n:np.zeros((len(K),N),np.int64) for n in ['production','demand','consumed','unmet','expired','overflow','travel_expired','transport_loss','sent','received','processed_input','process_loss','preserved_consumed']}
 week=C.defaultdict(lambda:C.Counter());before_stock=before_transit=before_process=0;routecount=0;maxlead=0;energy=np.zeros(N,np.float64);water=np.zeros(N,np.float64);dispatchsum=C.Counter();max_capacity_violation=0;stockpeak=np.zeros(N,np.int64);transitpeak=np.zeros(N,np.int64);freezedaypeak=np.zeros(N,np.int64);stockdays=np.zeros(N,np.int64);transitdays=np.zeros(N,np.int64);freeze_energy=np.zeros(N,float);freeze_water=np.zeros(N,float)
 for d in range(730):
  y=d//365;dy=d%365;m=int(np.searchsorted(np.cumsum(DAYS),dy,side='right'));w=dy//7
  if d==365:
   before_stock=sum(qty(q) for rr in Q for q in rr);before_transit=sum(n for packets in pending.values() for i,j,e,n,t in packets);before_process=sum(n for packets in processing.values() for i,j,e,n,t in packets)
   for a in count.values():a.fill(0)
   energy.fill(0);water.fill(0);stockpeak.fill(0);transitpeak.fill(0);freezedaypeak.fill(0);stockdays.fill(0);transitdays.fill(0);freeze_energy.fill(0);freeze_water.fill(0)
  for i,j,e,n,t in pending.pop(d,[]):
   exp_pending[i,j,t]-=n;assert exp_pending[i,j,t]>=0
   if e<=d:count['travel_expired'][i,j]+=n
   else:Q[i][j].append((e,n,t));count['received'][i,j]+=n
  for i,j,e,n,t in processing.pop(d,[]):Q[i][j].append((e,n,t))
  for i,k in enumerate(K):
   for j in range(N):
    q=Q[i][j];expired=sum(n for e,n,t in q if e<=d);Q[i][j]=q=[(e,n,t) for e,n,t in q if e>d];count['expired'][i,j]+=expired
    a=int(A[i,j,dy]);demand=int(D[i,j,dy]);count['production'][i,j]+=a;count['demand'][i,j]+=demand
    if a:q.append((d+shelf[k],a,0))
    puse=0
    if DIET and k=='animal':
     target=int(cplan[name,j,m]['planned_frozen_consumed_kg']);daily_target=target//DAYS[m]+(dy-BSTART[m]<target%DAYS[m])
     puse=min(demand,int(demand*processfrac[k]),daily_target,qty(q,1));take(q,puse,1)
    use=min(demand-puse,qty(q,0));take(q,use,0);extra=min(demand-use-puse,max(0,int(demand*processfrac.get(k,0))-puse),qty(q,1));take(q,extra,1);puse+=extra
    count['preserved_consumed'][i,j]+=puse;cons=use+puse;count['consumed'][i,j]+=cons;count['unmet'][i,j]+=demand-cons
    if y==1:week[w,k]['unmet']+=demand-cons;week[w,k]['harvest']+=a
  # Raw animal freezing is a one-day operation with 2% loss; frozen animal remains same edible group
  # and separate from processed vegetables. Planned freeze budget from the cold LP strictly enforced.
  actual_freeze_today=np.zeros(N,np.int64)
  if process:
   for j in range(N):
    r=cplan[name,j,m];q=Q[ai][j];amount=int(r['freeze_input_kg']);planned_today=amount//DAYS[m]+(dy-BSTART[m]<amount%DAYS[m])
    cap=int(r['freeze_capacity_kg'])//DAYS[m];available=int(pstore[ai,j])-qty(q,1)-int(exp_pending[ai,j,1])
    # No expired input, reserve only same-day dispatch of explicitly fresh animal food.
    fresh_out=int(fresh_out_daily[j,dy])
    reserve=max(0,fresh_out)
    n=min(cap,planned_today,max(0,qty(q,0)-reserve),max(0,available))
    if n:
     take(q,n,0);keep=n*98//100;count['processed_input'][ai,j]+=n;count['process_loss'][ai,j]+=n-keep
     processing[d+1].append((ai,j,d+1+processlife['animal'],keep,1));energy[j]+=n*.45;water[j]+=n*.001;freeze_energy[j]+=n*.45;freeze_water[j]+=n*.001;actual_freeze_today[j]=n
    # Reserve separate produce labor 5%/10%, and at most 25% remaining water; aqua makeup already removed.
    remaining_water=max(0,float(REPLAY[name,codes[j],m]['remaining_local_water_for_cold_m3'])*.25/DAYS[m])
    capv=min(int(workers[j]*(5 if workerfrac<=.15 else 10)),int(remaining_water/.002))
    k='produce';i=K.index(k);q=Q[i][j];future=[a%365 for a in range(dy+1,dy+8)];reserve=max(0,int(D[i,j,future].sum()-A[i,j,future].sum()))
    excess=max(0,qty(q,0)-reserve-int(store[i,j]//2)-int(planned_out[i,j,dy]));available=int(pstore[i,j])-qty(q,1)-int(exp_pending[i,j,1])
    n=min(capv,excess,max(0,available))
    if n:
     take(q,n,0);keep=n*90//100;count['processed_input'][i,j]+=n;count['process_loss'][i,j]+=n-keep
     processing[d+1].append((i,j,d+1+processlife[k],keep,1));energy[j]+=n*.5;water[j]+=n*.002
  # Actual physical direct dispatch each world day follows the monthly planning contract.
  remaining=[e[3]//365 for e in E];terminal=(term//365).tolist()
  coldE=[max(0,int((E[e][3]*DAYS[m]/365-edge_reserved[e,m])*coldshare/DAYS[m])) for e in range(len(E))]
  coldT=[max(0,int((term[j]*DAYS[m]/365-term_reserved[j,m])*coldshare/DAYS[m])) for j in range(N)]
  for i,a,b,edge,n,kind in planned.get(dy,[]):
   k=K[i];q=Q[i][a];hrs=E[edge][4];lead=max(1,math.ceil(hrs/(185/60)));loss=int(F[k]['transport_loss_bp'])
   future=[(dy+1)%365];reserve=max(0,int(D[i,a,future].sum()-A[i,a,future].sum()))
   capacity=min(n,remaining[edge],terminal[a],terminal[b],max(0,qty(q)-reserve))
   if capacity<=0:continue
   for typ in ((kind,) if kind>=0 else (0,1)):
    if typ and (not process or k not in processfrac):continue
    live=sum(v for e,v,t in q if t==typ and e>d+lead)
    actual=min(capacity,live)
    if typ and k=='animal':actual=min(actual,coldE[edge],coldT[a],coldT[b])
    if typ:
     dates=[v%365 for v in range(dy+1,dy+lead+8)]
     allowed=max(0,math.ceil(float(D[i,b,dates].sum())*processfrac[k])-qty(Q[i][b],1)-int(exp_pending[i,b,1]))
     actual=min(actual,allowed)
    if actual<=0:continue
    for exp,amount,t in take(q,actual,typ,d+lead):
     keep=amount*(10000-loss)//10000;count['transport_loss'][i,b]+=amount-keep
     if keep:pending[d+lead].append((i,b,exp,keep,t));exp_pending[i,b,t]+=keep
    count['sent'][i,a]+=actual;capacity-=actual;remaining[edge]-=actual;terminal[a]-=actual;terminal[b]-=actual
    assert min(remaining[edge],terminal[a],terminal[b])>=0
    routecount+=1;maxlead=max(maxlead,lead)
    if typ and k=='animal':
     coldE[edge]-=actual;coldT[a]-=actual;coldT[b]-=actual;assert min(coldE[edge],coldT[a],coldT[b])>=0
    if y==1:dispatchsum[a,b,k,lead,typ]+=actual
  # Recover missed deliveries from residual physical capacity, once each week, only perishable groups.
  # Do not borrow the following day's edge capacity; do not cannibalize the next week's scheduled local/export use.
  if dy%7==3:
   for k in ('animal','produce'):
    i=K.index(k);future=[v%365 for v in range(dy+1,dy+8)];fd=D[i][:,future].sum(1);fa=A[i][:,future].sum(1);fexport=planned_out[i][:,future].sum(1)
    own=np.array([qty(q) for q in Q[i]],np.int64);surplus=np.maximum(0,own-np.maximum(0,fd-fa)-fexport).tolist()
    need=np.maximum(0,fd-fa-own-exp_pending[i].sum(1)).tolist()
    for b in sorted((j for j in range(N) if need[j]>0),key=lambda j:(-need[j]/max(1,int(fd[j])),j)):
     for a in supply_order[b]:
      if need[b]<=0 or terminal[b]<=0:break
      if surplus[a]<=0 or terminal[a]<=0:continue
      q=Q[i][a]
      for path,nodes,lead,hrs in paths[a,b]:
       if need[b]<=0:continue
       for typ in ((0,1) if k=='animal' else (0,)):
        if lead>=(processlife[k] if typ else shelf[k]) or need[b]<=0:continue
        capx=min(min(remaining[e] for e in path),min(terminal[j]//(2 if j not in (a,b) else 1) for j in nodes),surplus[a])
        if typ:
         capx=min(capx,min(coldE[e] for e in path),min(coldT[j]//(2 if j not in (a,b) else 1) for j in nodes))
         allowed=max(0,math.ceil(float(D[i,b,future].sum())*processfrac[k])-qty(Q[i][b],1)-int(exp_pending[i,b,1]))
         capx=min(capx,allowed)
        if capx<=0:continue
        live=sum(n for e,n,t in q if t==typ and e>d+lead)
        den=10000**len(path);num=(10000-int(F[k]['transport_loss_bp']))**len(path)
        n=min(capx,live,(need[b]*den+num-1)//num)
        if n<=0:continue
        kept=0
        for exp,v,t in take(q,n,typ,d+lead):
         mass=int(v)*num//den;kept+=mass;count['transport_loss'][i,b]+=v-mass
         if mass:pending[d+lead].append((i,b,exp,mass,t));exp_pending[i,b,t]+=mass
        count['sent'][i,a]+=n;surplus[a]-=n;need[b]=max(0,need[b]-kept)
        for e in path:
         remaining[e]-=n;assert remaining[e]>=0
         if typ:coldE[e]-=n;assert coldE[e]>=0
        for j in nodes:
         v=n*(2 if j not in (a,b) else 1);terminal[j]-=v;assert terminal[j]>=0
         if typ:coldT[j]-=v;assert coldT[j]>=0
        routecount+=1;maxlead=max(maxlead,lead)
        if y==1:dispatchsum[a,b,k,lead,typ]+=n
  # Finite warehouse volume; distinguish fresh/dry and preserved. Overflow is not erased without recording.
  for i,k in enumerate(K):
   for j in range(N):
    q=Q[i][j]
    for typ,capmat in ((0,store),(1,pstore)):
     n=max(0,qty(q,typ)-int(capmat[i,j]))
     if n:take(q,n,typ);count['overflow'][i,j]+=n
  if y==1:
   zs=np.array([qty(q,1) for q in Q[ai]],np.int64);zt=exp_pending[ai,:,1]
   stockpeak=np.maximum(stockpeak,zs);transitpeak=np.maximum(transitpeak,zt);freezedaypeak=np.maximum(freezedaypeak,actual_freeze_today);stockdays+=zs;transitdays+=zt

 after_stock=sum(qty(q) for rr in Q for q in rr);after_transit=sum(n for packets in pending.values() for i,j,e,n,t in packets);after_process=sum(n for packets in processing.values() for i,j,e,n,t in packets)
 assert after_transit==int(exp_pending.sum())
 s={k:int(v.sum()) for k,v in count.items()};lhs=before_stock+before_transit+before_process+s['production'];rhs=after_stock+after_transit+after_process+sum(s[k] for k in ['consumed','expired','overflow','travel_expired','transport_loss','process_loss'])
 assert lhs==rhs,(name,lhs,rhs);assert s['demand']==s['consumed']+s['unmet'];assert s['travel_expired']==0
 for i,k in enumerate(K):
  for j,c in enumerate(codes):
   yearrows.append(dict(scenario=name+('_PLANNED_DIET' if DIET else ''),country_id=c,commodity=k,**{n+'_kg':int(x[i,j]) for n,x in count.items()},closing_stock_kg=qty(Q[i][j]),closing_in_transit_kg=int(exp_pending[i,j].sum()),actual_delivery=False))
 for (w,k),values in sorted(week.items()):weekly.append(dict(scenario=name+('_PLANNED_DIET' if DIET else ''),week=w+1,commodity=k,harvest_kg=values['harvest'],unmet_kg=values['unmet']))
 for j,c in enumerate(codes):
  coldmetrics.append(dict(scenario=name+('_PLANNED_DIET' if DIET else ''),country_id=c,frozen_stock_peak_kg=int(stockpeak[j]),frozen_in_transit_peak_kg=int(transitpeak[j]),freeze_peak_kg_per_world_day=int(freezedaypeak[j]),frozen_stock_kg_world_days=int(stockdays[j]),frozen_transit_kg_world_days=int(transitdays[j]),freezing_energy_kWh=round(freeze_energy[j],3),cold_warehouse_energy_kWh_sensitivity=round(stockdays[j]*.0015,3),cold_transit_energy_kWh_sensitivity=round(transitdays[j]*.002,3),freeze_freshwater_m3=round(freeze_water[j],3),actual_equipment=False))
  preserv.append(dict(scenario=name+('_PLANNED_DIET' if DIET else ''),country_id=c,processed_input_kg=int(count['processed_input'][:,j].sum()),process_loss_kg=int(count['process_loss'][:,j].sum()),processing_water_m3=round(water[j],3),incremental_energy_kWh=round(energy[j],3),actual_processing=False))
 for (a,b,k,lead,t),n in sorted(dispatchsum.items()):shiprows.append(dict(scenario=name+('_PLANNED_DIET' if DIET else ''),source=codes[a],destination=codes[b],commodity=k,lead_world_days=lead,preserved=bool(t),gross_shipped_kg=n,actual_shipping=False))
 result=dict(scenario=name+('_PLANNED_DIET' if DIET else ''),source=source,seasonal_warehouse=seasonal,conditional_preservation=process,**s,opening_stock_kg=before_stock,opening_transit_kg=before_transit,opening_processing_kg=before_process,closing_stock_kg=after_stock,closing_transit_kg=after_transit,closing_processing_kg=after_process,world_mass_error_kg=lhs-rhs,unmet_countries=int((count['unmet'].sum(0)>0).sum()),unmet_over1pct_countries=int((count['unmet'].sum(0)>count['demand'].sum(0)*.01).sum()),maximum_lead_world_days=maxlead,route_dispatch_batches_two_years=routecount,processing_water_m3=round(float(water.sum()),3),incremental_processing_kWh=round(float(energy.sum()),3),frozen_stock_energy_kWh=round(float(stockdays.sum())*.0015,3),frozen_transit_energy_kWh=round(float(transitdays.sum())*.002,3),frozen_peak_kg_sum_country_peaks=int(stockpeak.sum()),actual_supply=False)
 aud.append(result);print(result,flush=True)
 # checkpoint every case, no loss on timeout
 wr('daily-case-audit.tsv',aud);wr('country-daily-food-outcomes.tsv',yearrows);wr('weekly-food-outcomes.tsv',weekly);wr('processing-and-energy-plan.tsv',preserv);wr('shortest-route-dispatch.tsv',shiprows);wr('seasonal-warehouse-capacity.tsv',stockrows);wr('cold-equipment-and-energy-targets.tsv',coldmetrics)
