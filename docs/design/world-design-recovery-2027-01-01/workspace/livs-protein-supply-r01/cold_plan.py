from pathlib import Path
import csv,json,math,collections as C,numpy as np
from scipy.sparse import coo_matrix
from scipy.optimize import linprog
P=Path(__file__).resolve().parent;B=P.parent;A=B/'livs-agri-redesign-r01/monthly-fresh-optimized';S=B/'livs-minashiro-south-r02';PR=B/'livs-production-logistics-r01'
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
codes=sorted(r['country_id'] for r in read(B/'livs-economy-r01/177-country-economy-candidates.tsv'));DAYS=np.array([31,28,31,30,31,30,31,31,30,31,30,31]);BEGIN=np.r_[0,np.cumsum(DAYS)[:-1]]
def arrivals(m,lead):
 ds=(np.arange(BEGIN[m],BEGIN[m]+DAYS[m])+lead)%365
 return np.bincount(np.searchsorted(np.cumsum(DAYS),ds,side='right'),minlength=12)/DAYS[m]
# t units (1000 kg) for numerical conditioning, capacities/prod/demand exact relative to previous design.
E={}
for r in read(S/'overlay-grade12-borders.tsv'):
 if r['path_found']=='1':E['L-'+r['country_a']+'-'+r['country_b']]=(r['country_a'],r['country_b'],3723000.,float(r['distance_km'])/70+.5)
for r in read(S/'overlay-grade12-sea30.tsv'):
 h=(float(r['land_feeder_a_km'])+float(r['land_feeder_b_km']))/70+(float(r['sea_distance_km'])+float(r['coast_interface_km']))/25+1
 E['S30-'+r['country_a']+'-'+r['country_b']]=(r['country_a'],r['country_b'],5584500.,h)
term={r['country_id']:float(r['capacity_t']) for r in read(S/'overlay-terminal-throughput.tsv') if r['scenario']=='CONDITIONAL_OPEN_TARGET'}
baseflow=read(A/'annual-flow-ceiling.tsv');edge_used=C.Counter();term_used=C.Counter()
for r in baseflow:
 if r['commodity']=='animal':continue
 q=float(r['gross_t']);e=r['edge'];a=r['from_country'];b=r['to_country'];m=int(r['departure_month'])
 if m:
  lead=max(1,math.ceil(E[e][3]/(185/60)));ar=arrivals(m-1,lead)
  edge_used[e,m-1]+=q;term_used[a,m-1]+=q
  for j,v in enumerate(ar):term_used[b,j]+=q*v
 else:
  for j,dy in enumerate(DAYS):edge_used[e,j]+=q*dy/365;term_used[a,j]+=q*dy/365;term_used[b,j]+=q*dy/365
capE={(e,m):max(0,E[e][2]*DAYS[m]/365-edge_used[e,m]) for e in E for m in range(12)}
capT={(c,m):max(0,term[c]*DAYS[m]/365-term_used[c,m]) for c in codes for m in range(12)}
# Existing food shipments remain reserved, not reused to deliver animal food.
food=[r for r in read(A/'monthly-food-harvest.tsv') if r['commodity']=='animal'];base={(r['country_id'],int(r['month'])-1):int(r['net_harvest_kg'])/1000 for r in food};dem={(r['country_id'],int(r['month'])-1):int(r['demand_kg'])/1000 for r in food}
water={(r['country_id'],int(r['month'])-1):float(r['overflow_m3']) for r in read(A/'monthly-land-water-feed-plan.tsv')}
workers={r['country_id']:int(r['workers']) for r in read(B/'livs-economy-r01/6903-sector-employment-candidates.tsv') if r['scenario']=='HIGH' and r['sector']=='FOOD'}
fish={(r['scenario'],r['country_id'],int(r['month'])-1):int(r['wild_fish_net_kg'])/1000 for r in read(P/'conditional-wild-fish-monthly-supply.tsv')}
aq={(r['country_id'],int(r['month'])-1):r for r in read(P/'conditional-aquaculture-reallocation.tsv')}
class LP:
 def __init__(self):self.obj=[];self.b=[];self.rows=[];self.rhs=[];self.eq=[]
 def v(self,c=0,hi=None):
  i=len(self.obj);self.obj.append(c);self.b.append((0,hi));return i
 def r(self,rhs,eq=False):
  i=len(self.rhs);self.rhs.append(rhs);self.rows.append({});self.eq.append(eq);return i
 def p(self,i,j,v):
  if v:self.rows[i][j]=self.rows[i].get(j,0.)+v
 def solve(self):
  def make(eq):
   a=[];b=[];d=[];rhs=[]
   for i,z in enumerate(self.eq):
    if z!=eq:continue
    j=len(rhs);rhs.append(self.rhs[i])
    for k,v in self.rows[i].items():
     if v:a.append(j);b.append(k);d.append(v)
   return coo_matrix((d,(a,b)),shape=(len(rhs),len(self.obj))).tocsc(),np.array(rhs)
  ae,be=make(True);au,bu=make(False)
  res=linprog(np.array(self.obj),A_eq=ae,b_eq=be,A_ub=au,b_ub=bu,bounds=self.b,method='highs-ipm',options={'time_limit':150,'primal_feasibility_tolerance':1e-7,'dual_feasibility_tolerance':1e-7})
  if not res.success:raise RuntimeError(res.message)
  assert max(np.max(abs(ae@res.x-be)),np.max(au@res.x-bu))<.002
  return res
cases=[('COLD_30_CURRENT','NONE',.30,.15,.35),('COLD_70_CURRENT','NONE',.70,.15,.50),('COLD_70_WILD_SCREEN','SCREEN',.70,.15,.50),('COLD_70_WILD_HIGH','HIGH',.70,.30,.65)]
ALL=[];ROUTES=[];MONTH=[];SUM=[]
for name,fishcase,accept,workerfrac,coldshare in cases:
 print('plan',name,flush=True);lp=LP();fre={};fro={};need={};stock={};freeze={};fc={};zc={};un={};loss={};spillf={};spillz={};edge={};terminal={};cedge={};cterm={};fv={};source={};mc={};reserve_slack={};diet_slack={}
 for c in codes:
  pyear=sum(base[c,m] for m in range(12));dyear=sum(dem[c,m] for m in range(12))
  # Candidate capacities from local demand and producer trade. No newly verified warehouse.
  storecap=(dyear*60+pyear*30)/365
  for m in range(12):
   a=aq[c,m];fishnet=fish.get((fishcase,c,m),0.)
   # AQUACULTURE only for wild sensitivity scenarios; baseline cold comparisons retain fixed parent herd output.
   repl=int(a['livestock_net_reallocated_kg'])/1000 if fishcase!='NONE' else 0.
   aqnet=int(a['net_aquaculture_food_kg'])/1000 if fishcase!='NONE' else 0.
   src=base[c,m]-repl+aqnet+fishnet;source[c,m]=src
   fre[c,m]=lp.r(src,True);fro[c,m]=lp.r(0.,True);need[c,m]=lp.r(dem[c,m],True)
   # fresh equation: outflow/consumed/freeze/unused - arrivals = source.
   # frozen equation: closing - opening + outflow/consumed/unused - arrivals - freeze arrival = 0.
   cap_water=max(0.,water[c,m]-(float(a['makeup_water_m3']) if fishcase!='NONE' else 0.))
   # Reserve 25% spill and labor for produce processing; raw freezing 1 L fresh water per kg.
   maxfreeze=min(workers[c]*workerfrac*100*DAYS[m]/1000,cap_water*.75) # t eq because 1m3 / t
   freeze[c,m]=lp.v(c=.010,hi=maxfreeze);stock[c,m]=lp.v(c=.0001,hi=storecap)
   fc[c,m]=lp.v();zc[c,m]=lp.v(hi=dem[c,m]*accept);un[c,m]=lp.v(c=10,hi=dem[c,m]);spillf[c,m]=lp.v(c=.001);spillz[c,m]=lp.v(c=.001)
   for v in [fc[c,m],zc[c,m],un[c,m]]:lp.p(need[c,m],v,1)
   # Prefer a frozen reserve and actual frozen use so monthly feasibility is not achieved entirely on fragile fresh flow.
   target=dem[c,m]*accept*.5
   rr=lp.r(-target);v=lp.v(c=.3);diet_slack[c,m]=v;lp.p(rr,zc[c,m],-1);lp.p(rr,v,-1)
   target_stock=dem[c,m]*accept*7/DAYS[m];rr=lp.r(-target_stock);v=lp.v(c=.18);reserve_slack[c,m]=v;lp.p(rr,stock[c,m],-1);lp.p(rr,v,-1)

   for v in [fc[c,m],freeze[c,m],spillf[c,m]]:lp.p(fre[c,m],v,1)
   for v in [stock[c,m],zc[c,m],spillz[c,m]]:lp.p(fro[c,m],v,1)
   terminal[c,m]=lp.r(capT[c,m]);cterm[c,m]=lp.r(capT[c,m]*coldshare)
  for m in range(12):
   lp.p(fro[c,m],stock[c,(m-1)%12],-1)
   for j,v in enumerate(arrivals(m,1)):lp.p(fro[c,j],freeze[c,m],-.98*v)
 for e,(a,b,cap,h) in sorted(E.items()):
  lead=max(1,math.ceil(h/(185/60)))
  for m in range(12):
   edge[e,m]=lp.r(capE[e,m]);cedge[e,m]=lp.r(capE[e,m]*coldshare)
   for kind in ['fresh','frozen']:
    if kind=='fresh' and lead>=10:continue
    # Frozen product life 180 days candidate; per-edge cold logistics capacity distinct.
    if kind=='frozen' and lead>=180:continue
    for x,y in [(a,b),(b,a)]:
     v=lp.v(c=.001+.0001*h+(0.0003 if kind=='frozen' else 0));fv[e,m,kind,x,y]=v;lp.p(edge[e,m],v,1);lp.p(terminal[x,m],v,1)
     arr=arrivals(m,lead)
     if kind=='frozen':lp.p(cedge[e,m],v,1);lp.p(cterm[x,m],v,1)
     rows=fre if kind=='fresh' else fro;lp.p(rows[x,m],v,1)
     for j,fraction in enumerate(arr):
      if fraction:
       lp.p(rows[y,j],v,-.95*fraction);lp.p(terminal[y,j],v,fraction)
       if kind=='frozen':lp.p(cterm[y,j],v,fraction)
 res=lp.solve();x=res.x;print('solved',name,len(lp.obj),len(lp.rhs),float(sum(x[v] for v in un.values())),flush=True)
 for c in codes:
  for m in range(12):
   a=aq[c,m];src=source[c,m]
   MONTH.append(dict(scenario=name,country_id=c,month=m+1,prior_animal_kg=round(base[c,m]*1000),wild_fish_kg=round(fish.get((fishcase,c,m),0)*1000),reallocated_livestock_kg=int(a['livestock_net_reallocated_kg']) if fishcase!='NONE' else 0,aquaculture_net_kg=int(a['net_aquaculture_food_kg']) if fishcase!='NONE' else 0,new_animal_food_kg=round(src*1000),demand_kg=round(dem[c,m]*1000),planned_fresh_consumed_kg=round(x[fc[c,m]]*1000),planned_frozen_consumed_kg=round(x[zc[c,m]]*1000),planned_unmet_kg=round(x[un[c,m]]*1000),freeze_input_kg=round(x[freeze[c,m]]*1000),freeze_capacity_kg=round(lp.b[freeze[c,m]][1]*1000),frozen_closing_stock_kg=round(x[stock[c,m]]*1000),frozen_warehouse_cap_kg=round(lp.b[stock[c,m]][1]*1000),fresh_unused_kg=round(x[spillf[c,m]]*1000),frozen_unused_kg=round(x[spillz[c,m]]*1000),frozen_use_target_gap_kg=round(x[diet_slack[c,m]]*1000),frozen_reserve_target_gap_kg=round(x[reserve_slack[c,m]]*1000),cold_acceptance=accept,worker_fraction=workerfrac,cold_capacity_share=coldshare,actual_cold_supply=False))
 for (e,m,k,a,b),v in fv.items():
  if x[v]>1e-7:ROUTES.append(dict(scenario=name,edge=e,departure_month=m+1,kind=k,from_country=a,to_country=b,gross_kg=round(x[v]*1000),lead_world_days=max(1,math.ceil(E[e][3]/(185/60))),actual_route=False))
 r=[q for q in MONTH if q['scenario']==name];SUM.append(dict(scenario=name,variables=len(lp.obj),constraints=len(lp.rows),solver_status=res.message,annual_animal_food_kg=sum(q['new_animal_food_kg'] for q in r),annual_demand_kg=sum(q['demand_kg'] for q in r),monthly_plan_unmet_kg=sum(q['planned_unmet_kg'] for q in r),monthly_plan_frozen_consumed_kg=sum(q['planned_frozen_consumed_kg'] for q in r),annual_freeze_input_kg=sum(q['freeze_input_kg'] for q in r),annual_wild_fish_kg=sum(q['wild_fish_kg'] for q in r),annual_aquaculture_net_kg=sum(q['aquaculture_net_kg'] for q in r),actual_cold_supply=False))
 wr('monthly-animal-cold-plan.tsv',MONTH);wr('monthly-animal-cold-routes.tsv',ROUTES);wr('cold-planning-summary.tsv',SUM)
print(SUM)
