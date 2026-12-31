from pathlib import Path
import csv,math,collections as C,numpy as np,heapq
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
P=Path(__file__).resolve().parent;B=P.parent;A=B/'livs-agri-redesign-r01/monthly-fresh-optimized';S=B/'livs-minashiro-south-r02';R=B/'livs-climate-food-365-r01';ECO=B/'livs-economy-r01'
def t(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
D=np.array([31,28,31,30,31,30,31,31,30,31,30,31]);START=np.r_[0,np.cumsum(D)[:-1]]
E={r['country_id']:r for r in t(ECO/'177-country-economy-candidates.tsv')};sp={r['country_id']:r for r in t(B/'livs-agri-redesign-r01/177-country-production-specialization.tsv')};W={(r['country_id'],int(r['month'])-1):r for r in t(A/'monthly-land-water-feed-plan.tsv')};cl={(r['country_id'],int(r['month'])-1):r for r in t(R/'country-month-climate.tsv') if r['scenario']=='NORMAL'}
targets=['N06','N03'];focus={r['country_id'] for r in t(P/'priority-country-scenario-summary.tsv')};excluded={r['country_id'] for r in t(B/'livs-region-seat-site-r01/8-unresolved-conditions.tsv')}
edge={};graph=C.defaultdict(list)
for r in t(S/'overlay-grade12-borders.tsv'):
 if r['path_found']=='1':
  a,b=r['country_a'],r['country_b'];k='L-'+a+'-'+b;h=float(r['distance_km'])/70+.5;edge[k]=(a,b,h,3723000*1000);graph[a].append((b,k,h));graph[b].append((a,k,h))
for r in t(S/'overlay-grade12-sea30.tsv'):
 a,b=r['country_a'],r['country_b'];k='S30-'+a+'-'+b;h=(float(r['land_feeder_a_km'])+float(r['land_feeder_b_km']))/70+(float(r['sea_distance_km'])+float(r['coast_interface_km']))/25+1;edge[k]=(a,b,h,5584500*1000);graph[a].append((b,k,h));graph[b].append((a,k,h))
terminal={r['country_id']:int(r['capacity_t'])*1000 for r in t(S/'overlay-terminal-throughput.tsv') if r['scenario']=='CONDITIONAL_OPEN_TARGET'}
def shortest(src):
 best={src:0.};par={};hp=[(0.,src)]
 while hp:
  d,u=heapq.heappop(hp)
  if d>best[u]+1e-10:continue
  for v,k,h in graph[u]:
   nd=d+h
   if nd<best.get(v,float('inf'))-1e-10:best[v]=nd;par[v]=(u,k);heapq.heappush(hp,(nd,v))
 def path(v):
  p=[];nodes=[v];u=v
  while u!=src:
   u,k=par[u];p.append(k);nodes.append(u)
  return p,nodes
 return best,path
srcdetails={};paths={};cand=[]
# Rank nearest source with remaining land + seasonal unused rain capture and conditional workforce transfer.
for tar in targets:
 best,path=shortest(tar);rank=[]
 for c in E:
  if c in focus or c in excluded or c not in best:continue
  land=np.array([max(0,float(W[c,m]['land_cap_ha'])-float(W[c,m]['field_area_ha'])) for m in range(12)])
  water=np.array([float(W[c,m]['overflow_m3']) for m in range(12)])
  oldcap=float(sp[c]['workers_limit']);used=float(sp[c]['worker_use']);transfer=min(max(0,int(E[c]['employment_target'])-oldcap),int(E[c]['employment_target'])*.005);lab=max(0,oldcap-used)+transfer
  if land.max()<10000 or water.sum()<1e7 or lab<2000:continue
  if best[c]>(185/60)*35:continue
  rank.append((best[c],c,land,water,lab,transfer))
 for h,c,land,water,lab,transfer in sorted(rank,key=lambda x:x[:2])[:10]:
  pathids,nodes=path(c);lead=max(1,math.ceil(h/(185/60)));paths[c,tar]=(pathids,nodes,lead,h)
  srcdetails[c]=(land,water,lab,transfer)
  cand.append(dict(source=c,source_name=E[c]['name'],target=tar,target_name=E[tar]['name'],travel_real_h=round(h,4),world_days=lead,edge_count=len(pathids),path_edges=';'.join(pathids),existing_unused_worker_candidate=round(float(sp[c]['workers_limit'])-float(sp[c]['worker_use']),3),conditional_other_sector_transfer_cap=round(transfer,3),candidate_unused_peak_month_land_ha=round(float(land.max()),3),annual_unallocated_water_m3=round(float(water.sum()),3),actual_freight_or_crop=False))
wr('regional-feed-source-path-candidates.tsv',cand)
print('source',len(srcdetails),'paths',len(paths),flush=True)
F=[(r['profile'],r['ingredient'],int(r['cycle_days']),float(r['gross_equivalent_t_ha']),float(r['water_mm_cycle']),float(r['thermal_lo_C']),float(r['thermal_opt_lo_C']),float(r['thermal_opt_hi_C']),float(r['thermal_max_C'])) for r in t(P/'feed-crop-profiles.tsv')];K=['forage','grain','protein','oil']
class LP:
 def __init__(self):self.obj=[];self.b=[];self.rows=[];self.rhs=[];self.eq=[]
 def v(self,c=0,hi=None):i=len(self.obj);self.obj.append(c);self.b.append((0,hi));return i
 def r(self,rhs,eq=False):i=len(self.rhs);self.rhs.append(rhs);self.rows.append({});self.eq.append(eq);return i
 def p(self,r,v,x):
  if x:self.rows[r][v]=self.rows[r].get(v,0.)+float(x)
 def solve(self):
  def make(eq):
   r=[];c=[];v=[];rhs=[]
   for i,x in enumerate(self.eq):
    if x!=eq:continue
    j=len(rhs);rhs.append(self.rhs[i])
    for k,z in self.rows[i].items():
     if z:r.append(j);c.append(k);v.append(z)
   return coo_matrix((v,(r,c)),shape=(len(rhs),len(self.obj))).tocsc(),np.array(rhs)
  ae,be=make(True);au,bu=make(False);res=linprog(np.array(self.obj),A_eq=ae,b_eq=be,A_ub=au,b_ub=bu,bounds=self.b,method='highs')
  if not res.success:raise RuntimeError(res.message)
  assert max(np.max(abs(ae@res.x-be)),np.max(au@res.x-bu))<1e-5
  return res
# Share of 40% nonfood capacity. Food routes already reserved 60%, other uses unknown; no claim spare.
cases=[('FEED_TRADE_10',.10),('FEED_TRADE_25',.25)]
sourceplan=[];flows=[];targetrows=[];sumrows=[];ledger=[]
summary={r['country_id']:r for r in t(P/'priority-country-scenario-summary.tsv') if r['case']=='INTEGRATED_NORMAL'}
for sc,share in cases:
 lp=LP();Bal={};stock={};sourcecap={};edgecap={};termcap={};cropvars=[];flowvars=[];tarrows={};support={}
 # New additional feed demand equivalent (not added protein). Cap at remaining animal target gap.
 for c in targets:
  gross=int(summary[c]['target_gap_kg'])/.85/1e6;support[c]=lp.v(c=-1,hi=gross)
  for k,frac in zip(K,[.02,.63,.28,.065]):
   rr=lp.r(0.);tarrows[c,k]=rr;lp.p(rr,support[c],2.2*frac)
 for c,(land,water,lab,transfer) in srcdetails.items():
  la=[lp.r(land[m]/1000) for m in range(12)];wa=[lp.r(water[m]/1e6) for m in range(12)];work=lp.r(lab/1000)
  T=np.array([float(cl[c,m]['farm_air_C']) for m in range(12)]);liquid=np.array([float(cl[c,m]['farm_liquid_mm']) for m in range(12)])
  for k in K:
   for m in range(12):
    Bal[c,k,m]=lp.r(0.,True);stock[c,k,m]=lp.v(c=.00001)
   for m in range(12):
    lp.p(Bal[c,k,m],stock[c,k,m],1);lp.p(Bal[c,k,m],stock[c,k,(m-1)%12],-1)
  for p in F:
   name,k,cy,y,wm,lo,p0,p1,hi=p;fit=np.clip(np.minimum((T-lo)/(p0-lo),(hi-T)/(hi-p1)),0,1)
   for m in range(12):
    active=np.bincount(np.searchsorted(np.cumsum(D),np.arange(START[m],START[m]+cy)%365,side='right'),minlength=12)
    if np.min(fit[active>0])<.12:continue
    tf=float(np.sum(fit*active)/cy);tf=min(tf,float(np.min(fit[active>0]))*.4+tf*.6)
    if tf<.25:continue
    yld=y*tf*.85;harv=int(np.searchsorted(np.cumsum(D),(START[m]+cy-1)%365,side='right'));oc=np.bincount(np.searchsorted(np.cumsum(D),np.arange(START[m],START[m]+cy+10)%365,side='right'),minlength=12)>0;ir=np.maximum(0,wm*active/cy-liquid*.5*active/D)*.01/.85;w=yld/40
    v=lp.v(c=.00015+ir.sum()*.00002)
    for j in range(12):lp.p(la[j],v,oc[j]);lp.p(wa[j],v,ir[j])
    lp.p(work,v,w);lp.p(Bal[c,k,harv],v,-yld);cropvars.append((v,c,p,m,harv,yld,oc,ir,w))
  # Bound store to <= 365d of actual harvested ingredient, not unlimited historical stock.
  for k in K:
   for m in range(12):
    rr=lp.r(0);lp.p(rr,stock[c,k,m],1)
    for v,cc,p,_,_,yld,_,_,_ in cropvars:
     if cc==c and p[1]==k:lp.p(rr,v,-yld)
 for c,tar in sorted(paths):
  es,nodes,lead,h=paths[c,tar];loss=.98**len(es)
  for m in range(12):
   arrs=np.bincount(np.searchsorted(np.cumsum(D),(np.arange(START[m],START[m]+D[m])+lead)%365,side='right'),minlength=12)/D[m]
   for k in K:
    v=lp.v(c=.0003+.00002*h);lp.p(Bal[c,k,m],v,1);lp.p(tarrows[tar,k],v,-loss)
    for ed in es:
     # 40% other-freight / 60% prior food share, converted from prior food capacity.
     if (ed,m) not in edgecap:edgecap[ed,m]=lp.r(edge[ed][3]*(2/3)*share*D[m]/365/1e6)
     lp.p(edgecap[ed,m],v,1)
    for j in nodes:
     if (j,m) not in termcap:termcap[j,m]=lp.r(terminal[j]*(2/3)*share*D[m]/365/1e6)
     lp.p(termcap[j,m],v,2 if j not in (c,tar) else 1)
    flowvars.append((v,c,tar,k,m,arrs,loss,lead,es,nodes))
 res=lp.solve();x=res.x;arrive=C.Counter();produced=C.Counter();depart=C.Counter()
 for v,c,p,s,h,yld,oc,ir,w in cropvars:
  a=float(x[v])
  if a<1e-10:continue
  produced[c,p[1],h]+=a*yld*1e6;sourceplan.append(dict(case=sc,country_id=c,profile=p[0],ingredient=p[1],sow_month=s+1,harvest_month=h+1,area_ha=round(a*1000,4),net_feed_kg=round(a*yld*1e6),water_m3=round(float((a*ir).sum()*1e6)),workers=round(a*w*1000,4),actual_capacity=False))
 for v,c,tar,k,m,ar,loss,lead,es,nodes in flowvars:
  a=float(x[v])
  if a<1e-10:continue
  q=math.floor(a*1e6);depart[c,k,m]+=a*1e6
  for j,f in enumerate(ar):
   if f:arrive[tar,k,j]+=q*loss*f
  flows.append(dict(case=sc,source=c,target=tar,ingredient=k,departure_month=m+1,gross_kg=q,arriving_net_kg=math.floor(q*loss),lead_world_days=lead,edge_count=len(es),actual_freight=False))
 for c in srcdetails:
  for k in K:
   for m in range(12):
    o=x[stock[c,k,(m-1)%12]]*1e6;z=x[stock[c,k,m]]*1e6;assert abs(o+produced[c,k,m]-depart[c,k,m]-z)<2
    ledger.append(dict(case=sc,source=c,ingredient=k,month=m+1,stock_open_kg=round(o,3),harvest_kg=round(produced[c,k,m],3),ship_kg=round(depart[c,k,m],3),stock_close_kg=round(z,3),actual_supply=False))
 for tar in targets:
  for k in K:
   for m in range(12):targetrows.append(dict(case=sc,country_id=tar,ingredient=k,month=m+1,conditional_arrival_kg=math.floor(arrive[tar,k,m]),actual_arrival=False))
  sumrows.append(dict(case=sc,target=tar,conditional_balanced_poultry_gross_support_kg=round(x[support[tar]]*1e6),candidate_net_feed_arrival_kg=sum(math.floor(arrive[tar,k,m]) for k in K for m in range(12)),other_cargo_reserved_fraction=share,actual_supply=False))
 print(sc,[(c,round(x[support[c]]*1e6)) for c in targets],flush=True)
wr('regional-feed-export-field-plan.tsv',sourceplan);wr('regional-feed-shipments.tsv',flows);wr('regional-feed-target-arrivals.tsv',targetrows);wr('regional-feed-source-stock-ledger.tsv',ledger);wr('regional-feed-trade-summary.tsv',sumrows)
