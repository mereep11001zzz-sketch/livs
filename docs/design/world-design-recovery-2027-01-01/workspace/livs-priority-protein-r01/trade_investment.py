from pathlib import Path
import csv,math,json,collections as C,numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
ROOT=Path(__file__).resolve().parent;P=ROOT/'trade-investment-target';P.mkdir(exist_ok=True);B=ROOT.parent;A=B/'livs-agri-redesign-r01/monthly-fresh-optimized';R=B/'livs-climate-food-365-r01';PR=B/'livs-protein-supply-r01';ECO=B/'livs-economy-r01'
def t(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
days=np.array([31,28,31,30,31,30,31,31,30,31,30,31]);starts=np.r_[0,np.cumsum(days)[:-1]]
e={r['country_id']:r for r in t(ECO/'177-country-economy-candidates.tsv')};spec={r['country_id']:r for r in t(B/'livs-agri-redesign-r01/177-country-production-specialization.tsv')};gap={r['country_id']:int(r['unmet_kg']) for r in t(PR/'all-country-cold-daily-outcomes.tsv') if r['scenario']=='COLD_70_WILD_HIGH' and r['commodity']=='animal'}
focus=['N06','N03'];imports={(r['case'],r['country_id'],r['ingredient'],int(r['month'])-1):int(r['conditional_arrival_kg']) for r in t(ROOT/'regional-feed-target-arrivals.tsv')};print('focus',[(c,e[c]['name'],gap[c]) for c in focus],flush=True)
old=t(A/'country-crop-sowing-plan.tsv');oldp={r['profile']:r for r in t(A/'crop-profile-candidates.tsv')};oldw={(r['country_id'],int(r['month'])-1):r for r in t(A/'monthly-land-water-feed-plan.tsv')}
cl={(r['scenario'],r['country_id'],int(r['month'])-1):r for r in t(R/'country-month-climate.tsv')}
oldfood={(r['country_id'],int(r['month'])-1):int(r['net_harvest_kg']) for r in t(A/'monthly-food-harvest.tsv') if r['commodity']=='animal'}
species=t(PR/'livestock-species-monthly-plan.tsv');material=['forage','grain','protein','oil','mineral'];recipe={r['species']: [float(r[x]) for x in ['forage_dry_fraction','grain_fraction','protein_meal_fraction','oil_coproduct_fraction','mineral_other_fraction']] for r in t(PR/'feed-material-profiles.tsv')}
# design-only feed crop gross/net dry equivalent profiles; no human food outputs credited and no actual nutrition approval.
# crop cycle, gross dry feed-equivalent t/ha after product conversion but before 15% primary loss; water mm; thermal lo, plateau, hi
feed_profiles=[
 ('冷涼牧草・乾草','forage',95,5.5,280,1,10,24,33),
 ('暖地牧草・飼料草','forage',100,6.2,330,8,17,30,40),
 ('冷涼飼料穀物','grain',120,5.6,430,2,12,24,34),
 ('暖地飼料穀物','grain',110,6.3,480,9,20,30,39),
 ('冷涼飼料豆・たんぱく粕','protein',115,2.6,350,4,12,24,34),
 ('暖地飼料豆・たんぱく粕','protein',115,3.0,385,10,20,30,39),
 ('冷涼油糧・飼料副産物','oil',125,1.35,405,4,13,25,34),
 ('暖地油糧・飼料副産物','oil',120,1.55,440,10,20,31,39)]
wr('feed-crop-profiles.tsv',[dict(profile=p[0],ingredient=p[1],cycle_days=p[2],gross_equivalent_t_ha=p[3],water_mm_cycle=p[4],thermal_lo_C=p[5],thermal_opt_lo_C=p[6],thermal_opt_hi_C=p[7],thermal_max_C=p[8],primary_loss_pct=15,actual_crop=False) for p in feed_profiles])
def period(s,cycle):
 a=np.bincount(np.searchsorted(np.cumsum(days),np.arange(starts[s],starts[s]+cycle)%365,side='right'),minlength=12)
 return a,int(np.searchsorted(np.cumsum(days),(starts[s]+cycle-1)%365,side='right'))
def climate(sc,c):
 return [cl[sc,c,m] for m in range(12)]
def baseline(sc,c):
 r=[oldw[c,m] for m in range(12)];cr=climate('NORMAL',c);liquid=np.array([float(v['farm_liquid_mm']) for v in cr])
 fixedarea=np.zeros(12);fixedwater=np.zeros(12);animalarea=np.zeros(12);animalwater=np.zeros(12);feedarea=np.zeros(12);feedwater=np.zeros(12);fixedworkers=animalworkers=feedworkers=0.
 for z in old:
  if z['country_id']!=c:continue
  pr=oldp[z['profile']];k=z['commodity'];s=int(z['sow_month'])-1;cycle=int(pr['cycle_days']);a=float(z['area_ha']);gross=int(z['gross_kg']);w=float(pr['water_mm_cycle'])
  if k=='animal':occup=np.ones(12);active=days;by=days/365
  else:
   active,harv=period(s,cycle);oc,_=period(s,min(365,cycle+10));occup=(oc>0).astype(float)
   if z['profile'].startswith('果実'):occup=np.ones(12)
  # Recover monthly previous plan geometry/water. 1mm*ha =10m3.
  irrigation=np.maximum(0,w*active/cycle-liquid*.5*active/days)*10/.85*a
  if k=='animal':irrigation+=gross*.06*days/365
  if k=='feed':feedarea+=a*occup;feedwater+=irrigation;feedworkers+=float(z['workers_candidate'])
  elif k=='animal':animalarea+=a*occup;animalwater+=irrigation;animalworkers+=float(z['workers_candidate'])
  else:fixedarea+=a*occup;fixedwater+=irrigation;fixedworkers+=float(z['workers_candidate'])
 oldarea=np.array([float(v['field_area_ha']) for v in r]);oldwater=np.array([float(v['irrigation_m3']) for v in r])
 # Validate decomposition against prior plan; numeric precision only.
 areaerr=float(np.max(abs(fixedarea+animalarea+feedarea-oldarea)));watererr=float(np.max(abs(fixedwater+animalwater+feedwater-oldwater)))
 assert areaerr<.02 and watererr<100,(c,areaerr,watererr)
 # Re-estimate fixed human/animal irrigation under dry using same planted positions; preserve human food as fixed demand on resources (no claim actual yield).
 if sc!='NORMAL':
  liquid2=np.array([float(v['farm_liquid_mm']) for v in climate(sc,c)])
  fixedwater=np.zeros(12);animalwater=np.zeros(12)
  for z in old:
   if z['country_id']!=c or z['commodity']=='feed':continue
   pr=oldp[z['profile']];k=z['commodity'];s=int(z['sow_month'])-1;cycle=int(pr['cycle_days']);a=float(z['area_ha']);gross=int(z['gross_kg']);w=float(pr['water_mm_cycle'])
   active=days if k=='animal' else period(s,cycle)[0];ir=np.maximum(0,w*active/cycle-liquid2*.5*active/days)*10/.85*a
   if k=='animal':animalwater+=ir+gross*.06*days/365
   else:fixedwater+=ir
 # prior aggregate livestock feed proportions, NOT the previous already reallocated aquaculture feed.
 comp=np.zeros(5)
 for v in species:
  if v['country_id']==c and v['month']=='1':comp+=float(v['annual_feed_allocation_kg'])*np.array(recipe[v['species_profile']])
 # source local catchment candidate; all authorized farm area excluded from captured runoff, preserves previous conservative separation
 if sc=='NORMAL':capture=np.array([float(v['local_capture_m3']) for v in r]);dom=np.array([float(v['domestic_served_m3']) for v in r])
 else:
  cr=climate(sc,c);area=float(cr[0]['area_km2']);land=float(r[0]['land_cap_ha'])
  capture=np.maximum(0,(area*np.array([float(z['nonfarm_capture_mm']) for z in cr])-land/100*np.array([float(z['farm_capture_mm']) for z in cr]))*1000)
  # Domestic-only chronological priority with cyclic storage; no household water sacrificed to new animal output.
  dom_req=np.array([float(v['domestic_required_m3']) for v in r]);st=0.;dom=dom_req.copy();cap=float(r[0]['reservoir_limit_m3'])
  for y in range(4):
   for m in range(12):
    avail=st+capture[m];dom[m]=min(avail,dom_req[m]);st=min(cap,avail-dom[m])
 return dict(fixedarea=fixedarea,fixedwater=fixedwater,animalarea=animalarea,animalwater=animalwater,fixedworkers=fixedworkers,animalworkers=animalworkers,feedworkers=feedworkers,feedarea=feedarea,feedwater=feedwater,comp=comp,capture=capture,dom=dom,cap=float(r[0]['reservoir_limit_m3']),land=float(r[0]['land_cap_ha']),labor=float(spec[c]['workers_limit']),net=sum(oldfood[c,m] for m in range(12)),areaerr=areaerr,watererr=watererr)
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
  assert max(np.max(abs(ae@res.x-be)),np.max(au@res.x-bu))<1e-6
  return res
# All units field=1000 ha, food/ingredient=1e6 kg, water=1e6 m3, labor=1000 workers.
cases=[('TRADE25_TRAINING075','NORMAL',.0075,.92,1.5,0.,365),('TRADE25_SOURCE10','NORMAL',.0075,.92,1.5,.1,365),('TRADE25_SOURCE25','NORMAL',.0075,.92,1.5,.25,365),('TRADE25_SOURCE50','NORMAL',.0075,.92,1.5,.5,365)]
summary=[];fields=[];monthly=[];mat=[];decomp=[]
for c in focus:
 for case,sc,transfer,eff,resmult,extra_source,storedays in cases:
  bb=baseline(sc,c);pr=climate(sc,c);T=np.array([float(r['farm_air_C']) for r in pr]);liquid=np.array([float(r['farm_liquid_mm']) for r in pr]);lp=LP()
  # New labor is transferred from other jobs, no increase population or total employment. Conditional training, costs not validated.
  emp=int(e[c]['employment_target']);labor_extra=min(max(0,emp-bb['labor']),emp*transfer)
  # Fixed non-feed human crop output planning protected. Dry water constraint failure may require external irrigation for fixed food;
  # such source is explicitly counted, never silently reducing municipal/industrial supply.
  la=[lp.r((bb['land']-bb['fixedarea'][m])/1000) for m in range(12)]
  wa=[lp.r((bb['capture'][m]-bb['dom'][m]-bb['fixedwater'][m])/1e6,True) for m in range(12)]
  lab=lp.r((bb['labor']+labor_extra-bb['fixedworkers'])/1000)
  # existing herd retain fraction, new poultry gross million kg, cap target at own missing amount. Preserve herd before maximizing added output.
  herd=lp.v(c=-1000*max(bb['net']/1e6,1e-6),hi=1. if bb['net'] else 0.)
  new=lp.v(c=-1,hi=gap[c]/.85/1e6) # target new local poultry gross
  for m in range(12):
   lp.p(la[m],herd,bb['animalarea'][m]/1000);lp.p(wa[m],herd,bb['animalwater'][m]/1e6)
   lp.p(la[m],new,.5) # 2t gross / ha/year = 0.5kha per million kg
   lp.p(wa[m],new,.07*days[m]/365)
  lp.p(lab,herd,bb['animalworkers']/1000);lp.p(lab,new,1000/12000)
  ws=[lp.v(c=.0001,hi=bb['cap']*resmult/1e6) for m in range(12)]
  overflow=[lp.v() for m in range(12)]
  # For source-target sensitivity a bounded additional delivery requirement may be selected, not actual supply. Max 0.5x domestic gross per month.
  # Minimize needed water; separate source capacity and energy targets. If fixed crops alone cannot fit in dry, residual remains explicit.
  external=[lp.v(c=.002 if extra_source else 50,hi=max(0,bb['dom'][m]*extra_source)/1e6 if extra_source else 0.) for m in range(12)]
  # Negative control dry fixed priority infeasible: explicit external emergency for protected non-feed irrigation only, not credited animal resource.
  unmetfixed=[lp.v(c=1e8,hi=bb['fixedwater'][m]/1e6 if sc=='DRY_HOT' else 0.) for m in range(12)]
  for m in range(12):
   lp.p(wa[m],ws[m],1);lp.p(wa[m],ws[(m-1)%12],-1);lp.p(wa[m],overflow[m],1);lp.p(wa[m],external[m],-1);lp.p(wa[m],unmetfixed[m],-1)
  matbal={(k,m):lp.r(imports['FEED_TRADE_25',c,k,m]/1e6,True) for k in material[:4] for m in range(12)};unused={(k,m):lp.v(c=.0001) for k in material[:4] for m in range(12)}
  stores={(k,m):lp.v(c=.00002) for k in material[:4] for m in range(12)}
  # Feed store cap is 180 days of retained + new requirement per ingredient, finite and unchanged year to year.
  caprow={(k,m):lp.r(0.) for k in material[:4] for m in range(12)}
  pw=np.array(recipe['鶏・卵']); # poultry feed mass, 2.2kg/kg gross
  grossfeednew=2.2*pw
  for ki,k in enumerate(material[:4]):
   for m in range(12):
    lp.p(matbal[k,m],stores[k,m],1);lp.p(matbal[k,m],stores[k,(m-1)%12],-1);lp.p(matbal[k,m],unused[k,m],1)
    lp.p(matbal[k,m],herd,bb['comp'][ki]/1e6*days[m]/365);lp.p(matbal[k,m],new,grossfeednew[ki]*days[m]/365)
    lp.p(caprow[k,m],stores[k,m],1);lp.p(caprow[k,m],herd,-bb['comp'][ki]/1e6*storedays/365);lp.p(caprow[k,m],new,-grossfeednew[ki]*storedays/365)
  opts=[]
  for p in feed_profiles:
   label,k,cycle,yield0,watermm,lo,p0,p1,hi=p;fit=np.clip(np.minimum((T-lo)/(p0-lo),(hi-T)/(hi-p1)),0,1)
   for s in range(12):
    active,harvest=period(s,cycle)
    if np.min(fit[active>0])<.12:continue
    tf=float(np.sum(fit*active)/cycle);tf=min(tf,float(np.min(fit[active>0]))*.4+tf*.6)
    if tf<.25:continue
    grossyield=yield0*tf;netyield=grossyield*.85;oc,_=period(s,min(365,cycle+10));occ=(oc>0).astype(float)
    irrig=np.maximum(0,watermm*active/cycle-liquid*.5*active/days)*.01/eff
    # 40kg per worker-hour not asserted: annual dry product per assigned worker is candidate 40t; includes field/processing effort.
    worker=netyield/40
    v=lp.v(c=.0003+float(irrig.sum())*.00003)
    for m in range(12):lp.p(la[m],v,occ[m]);lp.p(wa[m],v,irrig[m])
    lp.p(lab,v,worker);lp.p(matbal[k,harvest],v,-netyield)
    opts.append((v,p,s,harvest,tf,netyield,occ,irrig,worker))
  res=lp.solve();x=res.x;h=float(x[herd]);n=float(x[new]);landused=bb['fixedarea'].copy()+h*bb['animalarea']+n*500;waterused=bb['fixedwater'].copy()+h*bb['animalwater']+n*.07*days/365*1e6;work=bb['fixedworkers']+h*bb['animalworkers']+n*1e6/12000
  feedhar=C.Counter();cropwater=np.zeros(12);feedland=np.zeros(12)
  for v,p,s,harvest,tf,netyield,occ,irrig,worker in opts:
   a=float(x[v])
   if a<1e-9:continue
   fields.append(dict(case=case,country_id=c,profile=p[0],ingredient=p[1],sow_month=s+1,harvest_month=harvest+1,area_ha=round(a*1000,5),net_feed_kg=round(a*netyield*1e6),thermal_factor=round(tf,6),irrigation_m3=round(float((a*irrig).sum()*1e6)),workers=round(a*worker*1000,5),actual_field=False))
   feedhar[p[1],harvest]+=a*netyield*1e6;landused+=a*occ*1000;feedland+=a*occ*1000;waterused+=a*irrig*1e6;cropwater+=a*irrig*1e6;work+=a*worker*1000
  reten=math.floor(bb['net']*h);add=math.floor(n*.85*1e6);assert reten<=bb['net'] and add<=gap[c]+1
  new_net=reten+add;target=bb['net']+gap[c];supplied=0;exttotal=0.
  net_month=np.floor(np.array([oldfood[c,m] for m in range(12)])*h+n*.85*1e6*days/365).astype(np.int64)
  for m in range(12):
   ext=x[external[m]]*1e6;exttotal+=ext;w0=x[ws[(m-1)%12]]*1e6;w1=x[ws[m]]*1e6;sp=x[overflow[m]]*1e6;mf=x[unmetfixed[m]]*1e6
   assert abs(w0+bb['capture'][m]+ext-bb['dom'][m]-waterused[m]+mf-sp-w1)<2.
   assert landused[m]<=bb['land']+.01
   monthly.append(dict(case=case,country_id=c,month=m+1,land_total_ha=round(landused[m],4),land_limit_ha=bb['land'],human_crop_reserved_ha=round(bb['fixedarea'][m],4),retained_herd_area_ha=round(h*bb['animalarea'][m],4),new_poultry_area_ha=round(n*500,4),feed_crop_area_ha=round(feedland[m],4),water_open_m3=round(w0,3),capture_m3=round(bb['capture'][m],3),domestic_industry_served_m3=round(bb['dom'][m],3),human_herd_feed_water_m3=round(waterused[m],3),conditional_extra_source_m3=round(ext,3),unmet_protected_human_irrigation_m3=round(mf,3),water_overflow_m3=round(sp,3),water_close_m3=round(w1,3),water_capacity_m3=round(bb['cap']*resmult,3),animal_net_candidate_kg=int(net_month[m]),actual_supply=False))
   supplied+=int(net_month[m])
   for ki,k in enumerate(material[:4]):
    d=(bb['comp'][ki]*h+n*grossfeednew[ki]*1e6)*days[m]/365;o=x[stores[k,(m-1)%12]]*1e6;z=x[stores[k,m]]*1e6
    imp=imports['FEED_TRADE_25',c,k,m];waste=x[unused[k,m]]*1e6;assert abs(o+feedhar[k,m]+imp-d-waste-z)<2.
    mat.append(dict(case=case,country_id=c,month=m+1,ingredient=k,opening_kg=round(o,3),harvest_kg=round(feedhar[k,m],3),conditional_import_kg=imp,unused_feed_kg=round(waste,3),feed_used_kg=round(d,3),closing_kg=round(z,3),storage_cap_kg=round((bb['comp'][ki]*h+n*grossfeednew[ki]*1e6)*storedays/365,3),actual_nutritional_adequacy=False))
  assert work<=bb['labor']+labor_extra+.01
  # Supply is integer floor monthly, retains old herd loss explicitly. Mineral inputs still external and unqualified.
  summary.append(dict(case=case,country_id=c,name=e[c]['name'],prior_animal_net_kg=bb['net'],prior_remaining_animal_gap_kg=gap[c],feed_storage_days=storedays,existing_herd_retained_fraction=round(h,6),new_local_poultry_net_kg=add,total_local_animal_candidate_kg=supplied,net_gain_vs_prior_kg=supplied-bb['net'],target_kg=target,target_gap_kg=max(0,target-supplied),peak_field_area_ha=round(float(landused.max()),4),field_cap_ha=bb['land'],food_workers_used=round(work,4),prior_worker_cap=bb['labor'],conditional_training_transfer_worker_cap=round(labor_extra,4),workers_transferred_need=max(0,round(work-bb['labor'],4)),annual_conditional_extra_source_m3=round(exttotal,3),extra_source_peak_m3_day=round(max(x[external[m]]*1e6/days[m] for m in range(12)),3),reservoir_increase_m3=round(bb['cap']*(resmult-1),3),conditional_regional_feed_arrival_kg=sum(imports['FEED_TRADE_25',c,k,m] for k in material[:4] for m in range(12)),unused_regional_or_local_feed_kg=round(sum(x[v]*1e6 for v in unused.values())),conditional_mineral_feed_input_kg=round(bb['comp'][4]*h+n*grossfeednew[4]*1e6),unmet_fixed_human_irrigation_m3=round(sum(x[v]*1e6 for v in unmetfixed),3),actual_supply=False))
  print(c,case,'ret',round(h,3),'gain kt',round((supplied-bb['net'])/1e6,2),'extra water Mm3',round(exttotal/1e6,2),flush=True)
 decomp.append(dict(country_id=c,max_prior_land_reconstruction_error_ha=bb['areaerr'],max_prior_water_reconstruction_error_m3=bb['watererr']))
wr('priority-country-scenario-summary.tsv',summary);wr('priority-feed-crop-planting.tsv',fields);wr('priority-monthly-land-water-animal.tsv',monthly);wr('priority-feed-material-inventory.tsv',mat);wr('prior-resource-decomposition-audit.tsv',decomp)
