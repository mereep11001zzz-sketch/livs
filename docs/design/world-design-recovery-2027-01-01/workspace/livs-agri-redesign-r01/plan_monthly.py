from pathlib import Path
import os,sys
import csv,json,math,collections as C,numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
BASE=Path(__file__).resolve().parent;B=BASE.parent;P=BASE/'monthly-fresh-optimized';P.mkdir(exist_ok=True);R=B/'livs-climate-food-365-r01';S=B/'livs-minashiro-south-r02';PR=B/'livs-production-logistics-r01'
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def wr(n,rs):
 if not rs:return
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
F=json.loads((PR/'physical-profiles.json').read_text());food=F['food'];K=list(food);DAYS=np.array([31,28,31,30,31,30,31,31,30,31,30,31]);START=np.r_[0,np.cumsum(DAYS)[:-1]]
# Crop profiles are fictional engineering design sensitivities, not agronomic claims.
# Yield dry edible-equivalent t/ha/harvest; water mm/cycle; thermal lo, plateau, hi. Values stay within prior target ranges.
profiles=[
 ('小麦','staple',120,4.8,450,2,12,24,34),
 ('水稲','staple',130,5.8,650,14,22,31,39),
 ('トウモロコシ','staple',110,6.3,480,9,20,30,39),
 ('根菜・いも（乾物換算）','staple',105,5.6,390,3,12,23,33),
 ('葉菜・冷涼野菜','produce',70,25.,370,3,11,25,34),
 ('果菜・温暖野菜','produce',90,31.5,440,10,19,31,40),
 ('果実・多年生果樹','produce',180,24.,520,8,17,29,38),
 ('冷涼豆','pulse',105,2.5,350,4,12,24,34),
 ('暖地豆','pulse',110,3.024,380,10,20,30,39),
 ('菜種・冷涼油糧','oil',125,1.18,420,4,13,25,34),
 ('暖地油糧','oil',120,1.386,455,10,20,31,39),
 ('飼料用冷涼穀物','feed',120,4.8,450,2,12,24,34),
 ('飼料用暖地穀物','feed',110,6.3,480,9,20,30,39),
]
# Fruit uses annual perennial plot occupancy even in dormant season; one annual harvest. 
# Animal output is steady annual candidate, existing .63t/ha annual maximum, local feed stock required; no new fisheries supply.
livestock=[('冷涼畜産','animal',365,.63,400,-8,5,25,38),('温暖畜産','animal',365,.63,400,0,14,30,42)]
allprofiles=profiles+livestock
wr('crop-profile-candidates.tsv',[dict(profile=p[0],commodity=p[1],cycle_days=p[2],gross_yield_t_ha=p[3],water_mm_cycle=p[4],thermal_min_C=p[5],thermal_plateau_low_C=p[6],thermal_plateau_high_C=p[7],thermal_max_C=p[8],actual_variety=False) for p in allprofiles])
E={r['country_id']:r for r in read(B/'livs-economy-r01/177-country-economy-candidates.tsv')};codes=sorted(E);N=len(codes);idx={c:i for i,c in enumerate(codes)}
farm={r['country_id']:r for r in read(PR/'708-farm-land-water-labor-limits.tsv') if r['scenario']=='TARGET'}
water={r['country_id']:r for r in read(PR/'708-water-budget-sensitivities.tsv') if r['scenario']=='TARGET'}
oldfood={(r['country_id'],r['commodity']):r for r in read(PR/'3540-food-commodity-production.tsv') if r['scenario']=='TARGET'}
cap={r['country_id']:float(r['minimum_storage_volume_m3_if_no_new_capture']) for r in read(PR/'177-dry-season-water-storage-targets.tsv')}
excluded={r['country_id'] for r in read(B/'livs-region-seat-site-r01/8-unresolved-conditions.tsv')}
cl={(r['scenario'],r['country_id'],int(r['month'])-1):r for r in read(R/'country-month-climate.tsv')}
therm={(r['scenario'],r['country_id'],r['commodity'],int(r['month'])-1):float(r['thermal_activity']) for r in read(R/'crop-month-thermal.tsv')}
# Network same revised geometry; annual planning only. 1e6kg units.
ed=[]
for e in read(S/'overlay-grade12-borders.tsv'):
 if e['path_found']=='1':ed.append(('L-'+e['country_a']+'-'+e['country_b'],e['country_a'],e['country_b'],3723,float(e['distance_km'])/70+.5))
for e in read(S/'overlay-grade12-sea30.tsv'):
 h=(float(e['land_feeder_a_km'])+float(e['land_feeder_b_km']))/70+(float(e['sea_distance_km'])+float(e['coast_interface_km']))/25+1
 ed.append(('S30-'+e['country_a']+'-'+e['country_b'],e['country_a'],e['country_b'],5584.5,h))
ed.sort();term={r['country_id']:int(r['capacity_t'])/1000 for r in read(S/'overlay-terminal-throughput.tsv') if r['scenario']=='CONDITIONAL_OPEN_TARGET'}
# 1 worker-year in units derived from prior mixed-meal assumption; shares are design allocations, not measured sector productivity.
part={'staple':.30,'produce':.25,'pulse':.12,'oil':.08,'animal':.25}
grosskg={k:float(food[k]['kg_per_meal']) for k in K};grosskg['staple']+=float(food['animal']['kg_per_meal'])*2.5/.85 # gross additional feed to deliver net 2.5kg
labor={k:1000*part[k]/(56700*grosskg[k]) for k in K};labor['feed']=labor['staple']
def tempfactor(t,p):
 lo,plo,phi,hi=p[5:9]
 return np.clip(np.minimum((t-lo)/(plo-lo),(hi-t)/(hi-phi)),0,1)
def period(s,cycle):
 a=np.zeros(12);months=np.searchsorted(np.cumsum(DAYS),np.arange(START[s],START[s]+cycle)%365,side='right')
 a=np.bincount(months,minlength=12);h=int(np.searchsorted(np.cumsum(DAYS),(START[s]+cycle-1)%365,side='right'));return a,h
# sparse model construction, no dense matrix. Each coefficient added to constraint maps.
class LP:
 def __init__(self):
  self.names=[];self.obj=[];self.bounds=[];self.constraints=[];self.rhs=[];self.eq=[]
 def var(self,name,lo=0,hi=None,c=0):
  i=len(self.obj);self.obj.append(c);self.bounds.append((lo,hi));self.names.append(name);return i
 def row(self,rhs,eq=False):
  j=len(self.rhs);self.rhs.append(rhs);self.eq.append(eq);self.constraints.append({});return j
 def put(self,row,col,v):
  if v:self.constraints[row][col]=self.constraints[row].get(col,0.)+float(v)
 def solve(self):
  eqi={i:j for j,i in enumerate(i for i,v in enumerate(self.eq) if v)};ubi={i:j for j,i in enumerate(i for i,v in enumerate(self.eq) if not v)}
  def make(mapping):
   a=[];b=[];d=[];rhs=[]
   for i,j in mapping.items():
    rhs.append(self.rhs[i])
    for col,v in self.constraints[i].items():
     if v:a.append(j);b.append(col);d.append(v)
   return coo_matrix((d,(a,b)),shape=(len(mapping),len(self.obj))).tocsc(),np.array(rhs)
  Aeq,beq=make(eqi);Aub,bub=make(ubi)
  result=linprog(np.array(self.obj),A_ub=Aub,b_ub=bub,A_eq=Aeq,b_eq=beq,bounds=self.bounds,method='highs-ipm',options={'time_limit':210,'primal_feasibility_tolerance':1e-7,'dual_feasibility_tolerance':1e-7})
  if not result.success:raise RuntimeError((result.status,result.message))
  assert np.max(Aub@result.x-bub)<1e-4 and np.max(abs(Aeq@result.x-beq))<1e-4
  return result
def climate_input(sc,c):
 r=[cl[sc,c,m] for m in range(12)];T=np.array([float(x['farm_air_C']) for x in r]);liquid=np.array([float(x['farm_liquid_mm']) for x in r]);area=float(r[0]['area_km2'])
 land=min(float(farm[c]['farm_land_budget_ha']),area*100)*.001
 if c=='N08':land*=1-301.069296/(area+301.069296)
 if c in excluded:land=0.
 # Reserve the entire authorized agricultural area from runoff collection, not merely planted plot area.
 inflow=np.maximum(0,(area*np.array([float(x['nonfarm_capture_mm']) for x in r])-land*10*np.array([float(x['farm_capture_mm']) for x in r]))*.001)
 pop=int(E[c]['population_P0']);share=1-(120000/pop if c=='N08' else 0)
 dom=(float(water[c]['municipal_gross_required_m3'])+float(water[c]['industrial_required_m3']))/1e6*DAYS/365*share;capac=cap[c]/1e6*share
 # Domestic-only cyclic water priority, start empty, converge through five annual repeats.
 stock=0;short=[]
 for y in range(5):
  short=[]
  for m in range(12):
   available=stock+inflow[m];u=min(available,dom[m]);short.append(max(0,dom[m]-u));stock=min(capac,available-u)
 served=dom-np.array(short)
 return dict(T=T,liquid=liquid,land=land,inflow=inflow,dom=dom,domserved=served,capac=capac,labor=float(farm[c]['food_workers_candidate'])/1000 if c not in excluded else 0)
def option(sc,c,p,s,ci):
 T=ci['T'];name,k,cycle,yield0,water0,*_=p
 if k=='animal':
  a=DAYS.copy();harv=-1;tf=float(np.sum(tempfactor(T,p)*DAYS)/365);occ=np.ones(12);monthly=DAYS/365
 else:
  a,harv=period(s,cycle);fit=tempfactor(T,p);tf=float(np.sum(fit*a)/cycle)
  # Require continuous usable season, allow minor shoulder-month stress. 
  if np.min(fit[a>0])<.12:return None
  tf=min(tf,float(np.min(fit[a>0]))*.40+tf*.60)
  a2,_=period(s,min(365,cycle+10));occ=(a2>0).astype(float);monthly=np.eye(12)[harv]
  if name.startswith('果実'):occ=np.ones(12)
 if tf<.25:return None
 # Temperature-sensitive yield bounded by the profile; no production bonus. Crop rain only on active field.
 gross=yield0*tf;net=gross*.85
 watermm=water0*a/cycle;ir=np.maximum(0,watermm-ci['liquid']*.50*a/DAYS)*.01/.85
 if k=='animal':ir+=gross*.06*DAYS/365 # 60 L per kg = 0.06 million m3 per million kg
 return dict(name=name,k=k,s=s,harvest=harv,tf=tf,gross=gross,net=net,occ=occ,monthly=monthly,ir=ir,labor=gross*labor[k])
if __name__ == '__main__':
 allplans=[];allwater=[];annual=[];monthly=[];routes=[];solves=[]
 for scenario in (['NORMAL']):
  print('build',scenario,flush=True);lp=LP();CI={c:climate_input(scenario,c) for c in codes}
  Land={};Lab={};Wat={};Feed={};Food={};Term={};FC={};stockW={};stockF={};spillW={};unmet={};extra={};opts=[];flowv={}
  Season={};Reg={};Margin={};slack={};Fresh={};MonthTerm={};FreshUnmet={};FreshExtra={};diversity={}
  if '--seasonal' in sys.argv:
   regions=sorted({E[c]['region'] for c in codes})
   for k in K:
    d=sum(int(oldfood[c,k]['demand_kg']) for c in codes)/1e6
    Margin[k]=lp.row(-d*1.05);v=lp.var(('annual_margin_short',k),c=.18/float(food[k]['kg_per_meal']));lp.put(Margin[k],v,-1);slack['annual',k]=v
    if k in ('produce','animal'):
     for m in range(12):
      Season[k,m]=lp.row(-d*DAYS[m]/365*.95);v=lp.var(('global_season_short',k,m),c=.14/float(food[k]['kg_per_meal']));lp.put(Season[k,m],v,-1);slack['global',k,m]=v
      for r in regions:
       dr=sum(int(oldfood[c,k]['demand_kg']) for c in codes if E[c]['region']==r)/1e6
       Reg[r,k,m]=lp.row(-dr*DAYS[m]/365*.65);v=lp.var(('regional_season_short',r,k,m),c=.065/float(food[k]['kg_per_meal']));lp.put(Reg[r,k,m],v,-1);slack['regional',r,k,m]=v

  staple_demand=sum(int(oldfood[c,'staple']['demand_kg']) for c in codes)/1e6
  for pname in ('小麦','水稲','トウモロコシ','根菜・いも（乾物換算）'):
   diversity[pname]=lp.row(-staple_demand*.10);v=lp.var(('staple_diversity_short',pname),c=.22/float(food['staple']['kg_per_meal']));lp.put(diversity[pname],v,-1);slack['staple_diversity',pname]=v
  for c in codes:
   Fresh[c]={k:[lp.row(int(oldfood[c,k]['demand_kg'])/1e6*DAYS[m]/365,True) for m in range(12)] for k in ('produce','animal')}
   MonthTerm[c]=[lp.row(term[c]*DAYS[m]/365) for m in range(12)]
   for k in ('produce','animal'):
    d=int(oldfood[c,k]['demand_kg'])/1e6
    for m in range(12):
     u=lp.var((c,k,'fresh_month_unmet',m),hi=d*DAYS[m]/365,c=1/float(food[k]['kg_per_meal']))
     e=lp.var((c,k,'fresh_month_unused',m),c=.00005)
     FreshUnmet[c,k,m]=u;FreshExtra[c,k,m]=e;lp.put(Fresh[c][k][m],u,1);lp.put(Fresh[c][k][m],e,-1)
  for c in codes:
   ci=CI[c];Land[c]=[lp.row(ci['land']) for m in range(12)];Lab[c]=lp.row(ci['labor']);Wat[c]=[lp.row(ci['inflow'][m]-ci['domserved'][m],True) for m in range(12)]
   Feed[c]=[lp.row(0.,True) for m in range(12)];FC[c]=[lp.row(0.) for m in range(12)]
   Food[c]={k:lp.row(int(oldfood[c,k]['demand_kg'])/1e6,True) for k in K if k not in ('produce','animal')};Term[c]=lp.row(term[c])
   stockW[c]=[lp.var((c,'water_stock',m),hi=ci['capac'],c=.0000001) for m in range(12)]
   spillW[c]=[lp.var((c,'spill',m)) for m in range(12)]
   stockF[c]=[lp.var((c,'feed_stock',m),c=.0000001) for m in range(12)]
   for m in range(12):
    lp.put(Wat[c][m],stockW[c][m],1);lp.put(Wat[c][m],stockW[c][(m-1)%12],-1);lp.put(Wat[c][m],spillW[c][m],1)
    lp.put(Feed[c][m],stockF[c][m],1);lp.put(Feed[c][m],stockF[c][(m-1)%12],-1);lp.put(FC[c][m],stockF[c][m],1)
   for k in K:
    if k in ('produce','animal'):continue
    # Weight shortages by equivalent missing fraction of mixed basket. Avoid favoring sheer mass.
    u=lp.var((c,k,'unmet'),hi=int(oldfood[c,k]['demand_kg'])/1e6,c=1/float(food[k]['kg_per_meal']))
    e=lp.var((c,k,'unused'),c=.00005);unmet[c,k]=u;extra[c,k]=e;lp.put(Food[c][k],u,1);lp.put(Food[c][k],e,-1)
   if ci['land']==0:continue
   for p in allprofiles:
    for s in (range(12) if p[1]!='animal' else [0]):
     x=option(scenario,c,p,s,ci)
     if x is None:continue
     v=lp.var((c,x['name'],s),c=.0002+float(x['ir'].sum())*.00002);opts.append((c,v,x))
     for m in range(12):
      lp.put(Land[c][m],v,x['occ'][m]);lp.put(Wat[c][m],v,x['ir'][m])
     lp.put(Lab[c],v,x['labor'])
     k=x['k']
     if k=='feed':
      lp.put(Feed[c][x['harvest']],v,-x['net'])
     else:
      if k in ('produce','animal'):
       for m in range(12):lp.put(Fresh[c][k][m],v,x['net']*x['monthly'][m])
      else:lp.put(Food[c][k],v,x['net'])
      if x['name'] in diversity:lp.put(diversity[x['name']],v,-x['net'])
      if '--seasonal' in sys.argv:
       lp.put(Margin[k],v,-x['net'])
       if k in ('produce','animal'):
        for m in range(12):
         lp.put(Season[k,m],v,-x['net']*x['monthly'][m]);lp.put(Reg[E[c]['region'],k,m],v,-x['net']*x['monthly'][m])

      if k=='animal':
       for m in range(12):
        lp.put(Feed[c][m],v,2.5*x['gross']*x['monthly'][m])
        # Feed store bounded by 180 days of annual animal feed design. Separate from human food.
        lp.put(FC[c][m],v,-2.5*x['gross']*180/365)
  # Monthly fresh shipment proxy. A direct edge has physical lead time; arrivals crossing month boundaries
  # are split by uniform departure timing. Multi-hop exact daily handling remains the independent dispatch test.
  for eid,a,b,capacity,h in ed:
   ar=lp.row(capacity);mr=[lp.row(capacity*DAYS[m]/365) for m in range(12)]
   for k in K:
    loss=int(food[k]['transport_loss_bp'])/10000
    if k in ('produce','animal'):
     lead=max(1,math.ceil(h/(185/60)));limit=14 if k=='produce' else 10
     if lead>=limit:continue
     for m in range(12):
      carry=min(1,lead/DAYS[m])
      for x,y in [(a,b),(b,a)]:
       v=lp.var((eid,x,y,k,m+1),c=.00025+.00002*h);flowv[eid,x,y,k,m+1]=v
       lp.put(ar,v,1);lp.put(mr[m],v,1);lp.put(Term[x],v,1);lp.put(Term[y],v,1)
       lp.put(MonthTerm[x][m],v,1);lp.put(MonthTerm[y][m],v,1-carry);lp.put(MonthTerm[y][(m+1)%12],v,carry)
       lp.put(Fresh[x][k][m],v,-1);lp.put(Fresh[y][k][m],v,(1-loss)*(1-carry));lp.put(Fresh[y][k][(m+1)%12],v,(1-loss)*carry)
    else:
     for x,y in [(a,b),(b,a)]:
      v=lp.var((eid,x,y,k,0),c=.00025+.00002*h);flowv[eid,x,y,k,0]=v;lp.put(ar,v,1);lp.put(Term[x],v,1);lp.put(Term[y],v,1);lp.put(Food[x][k],v,-1);lp.put(Food[y][k],v,1-loss)
      for m in range(12):
       f=DAYS[m]/365;lp.put(mr[m],v,f);lp.put(MonthTerm[x][m],v,f);lp.put(MonthTerm[y][m],v,f)
  print('solve',scenario,len(lp.obj),len(lp.rhs),flush=True);result=lp.solve();xx=result.x;print('optimal',scenario,result.fun,flush=True)
  harvest=C.defaultdict(float);usedLand=C.defaultdict(float);usedWater=C.defaultdict(float);usedLabor=C.defaultdict(float);grossAnimal=C.defaultdict(float);feedYield=C.defaultdict(float);feedUse=C.defaultdict(float)
  for c,v,x in opts:
   a=xx[v]
   if a<1e-8:continue
   allplans.append(dict(scenario=scenario,country_id=c,profile=x['name'],commodity=x['k'],sow_month=x['s']+1,harvest_month=x['harvest']+1 if x['harvest']>=0 else 0,area_ha=round(a*1000,6),thermal_factor=round(x['tf'],7),gross_kg=round(a*x['gross']*1e6),net_kg=round(a*x['net']*1e6),workers_candidate=round(a*x['labor']*1000,6),irrigation_m3=round(a*x['ir'].sum()*1e6),actual_farm=False))
   usedLabor[c]+=a*x['labor']
   for m in range(12):
    usedLand[c,m]+=a*x['occ'][m];usedWater[c,m]+=a*x['ir'][m]
    if x['k']=='feed':feedYield[c,m]+=a*x['net']*x['monthly'][m]
    else:
     harvest[c,x['k'],m]+=a*x['net']*x['monthly'][m]
     if x['k']=='animal':grossAnimal[c,m]+=a*x['gross']*x['monthly'][m];feedUse[c,m]+=2.5*a*x['gross']*x['monthly'][m]
  for (eid,a,b,k,m),v in flowv.items():
   if xx[v]>1e-8:routes.append(dict(scenario=scenario,edge=eid,from_country=a,to_country=b,commodity=k,departure_month=m,gross_t=round(xx[v]*1000,6),loss_rate_bp=food[k]['transport_loss_bp'],actual_route=False))
  for c in codes:
   ci=CI[c]
   for m in range(12):
    opening=xx[stockW[c][(m-1)%12]];closing=xx[stockW[c][m]];spill=xx[spillW[c][m]];assert abs(opening+ci['inflow'][m]-ci['domserved'][m]-usedWater[c,m]-spill-closing)<1e-4
    f0=xx[stockF[c][(m-1)%12]];f1=xx[stockF[c][m]];assert abs(f0+feedYield[c,m]-feedUse[c,m]-f1)<1e-4
    assert usedLand[c,m]<=ci['land']+1e-4
    allwater.append(dict(scenario=scenario,country_id=c,month=m+1,field_area_ha=round(usedLand[c,m]*1000,4),land_cap_ha=round(ci['land']*1000,4),opening_water_m3=round(opening*1e6,3),local_capture_m3=round(ci['inflow'][m]*1e6,3),domestic_required_m3=round(ci['dom'][m]*1e6,3),domestic_served_m3=round(ci['domserved'][m]*1e6,3),irrigation_m3=round(usedWater[c,m]*1e6,3),overflow_m3=round(spill*1e6,3),closing_water_m3=round(closing*1e6,3),reservoir_limit_m3=round(ci['capac']*1e6,3),feed_open_kg=round(f0*1e6,3),feed_harvest_kg=round(feedYield[c,m]*1e6,3),feed_consumption_kg=round(feedUse[c,m]*1e6,3),feed_close_kg=round(f1*1e6,3),actual_supply=False))
   assert usedLabor[c]<=ci['labor']+1e-4
   for k in K:
    produced=sum(harvest[c,k,m] for m in range(12));demand=int(oldfood[c,k]['demand_kg']);dm=np.floor(demand*DAYS/365).astype(np.int64);dm[-1]+=demand-dm.sum()
    # Exact integer daily inputs with conservative floor, monthly splits don't create mass.
    hraw=np.array([harvest[c,k,m]*1e6 for m in range(12)]);hh=np.floor(np.maximum(hraw,0)).astype(np.int64)
    annual.append(dict(scenario=scenario,country_id=c,commodity=k,net_food_kg=int(hh.sum()),demand_kg=demand,annual_plan_unmet_kg=round((sum(xx[FreshUnmet[c,k,m]] for m in range(12)) if k in ('produce','animal') else xx[unmet[c,k]])*1e6),annual_plan_unused_kg=round((sum(xx[FreshExtra[c,k,m]] for m in range(12)) if k in ('produce','animal') else xx[extra[c,k]])*1e6),workers_used_total=round(usedLabor[c]*1000,3),workers_limit=round(ci['labor']*1000,3),actual_production=False))
    for m in range(12):monthly.append(dict(scenario=scenario,country_id=c,commodity=k,month=m+1,days=int(DAYS[m]),net_harvest_kg=int(hh[m]),demand_kg=int(dm[m]),actual_production=False))
  q=[r for r in annual if r['scenario']==scenario]
  solves.append(dict(scenario=scenario,solver_status=result.message,variables=len(lp.obj),constraints=len(lp.rhs),objective=result.fun,annual_total_food_kg=sum(r['net_food_kg'] for r in q),annual_demand_kg=sum(r['demand_kg'] for r in q),annual_planning_unmet_kg=sum(r['annual_plan_unmet_kg'] for r in q),actual_supply=False))
  print(solves[-1],flush=True)
  if '--seasonal' in sys.argv:
   wr('seasonal-soft-target-slack.tsv',[dict(scope=k[0],commodity_or_region=k[1],target_id=':'.join(map(str,k[2:])),remaining_gap_kg=round(xx[v]*1e6)) for k,v in slack.items()])

 wr('country-crop-sowing-plan.tsv',allplans);wr('monthly-land-water-feed-plan.tsv',allwater);wr('annual-country-food-plan.tsv',annual);wr('monthly-food-harvest.tsv',monthly);wr('annual-flow-ceiling.tsv',routes);wr('solver-results.tsv',solves)
