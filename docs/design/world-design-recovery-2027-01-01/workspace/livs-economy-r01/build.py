from pathlib import Path
import csv,json,collections as C,hashlib,math
from fractions import Fraction as F
P=Path(__file__).resolve().parent;B=P.parent
sources={}
def read(p):
 b=(B/p).read_bytes();sources[p]=hashlib.sha256(b).hexdigest();return b.decode('utf-8-sig')
def t(p,delim='\t'):return list(csv.DictReader(read(p).splitlines(),delimiter=delim))
def idx(r,k='country_id'):
 d={x[k]:x for x in r};assert len(d)==len(r);return d
def wr(p,r):
 with (P/p).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(r[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(r)
def alloc(total,weights):
 keys=list(weights);den=sum(weights.values());raw={k:F(total)*F(weights[k])/den for k in keys};out={k:math.floor(x) for k,x in raw.items()}
 for k in sorted(keys,key=lambda k:(-(raw[k]-out[k]),k))[:total-sum(out.values())]:out[k]+=1
 assert sum(out.values())==total and all(n>=0 for n in out.values());return out
def bp(n,r):return int(n*r//10000)
def rnd(x):return round(float(x),6)
def weighted_med(groups):
 n=sum(h for _,h in groups);a=0
 for wage,h in sorted(groups):
  a+=h
  if a*2>=n:return wage
 return 0
def is_tax(gross,rates,M):
 A=M*12;edges=[0,A//2,A*5//4,A*5//2,A*5,10**40]
 return sum(bp(max(0,min(gross,hi)-lo),r) for lo,hi,r in zip(edges,edges[1:],rates))
def costprice(base,factor):return max(1,int((base*factor+5000)//10000))
def pct(f):return round(float(f*100),3)
S=json.loads((P/'sector-profiles.json').read_text());pol=json.loads(read('livs-domestic-policy-r01/profiles.json'));sector=S['sectors']
D=idx([json.loads(l) for f in sorted((B/'livs-history-society-r01').glob('country-dossier-*.jsonl')) for l in read(str(f.relative_to(B))).splitlines()])
L=idx(t('livs-domestic-policy-r01/177-country-policy-numeric-drafts.tsv'))
C0=idx(t('livs-institution-integration-r01/177-country-institution-ledger.tsv'))
G=idx(t('livs-history-society-r05/geo-177-crosswalk.tsv'))
Q=idx(t('livs-country-specific-r01/source/conditions.csv',','))
CL=idx(t('livs-country-specific-r01/source/climate-access.csv',','))
H=t('livs-history-transmission-r01/259-transmission-chains.tsv')
T=idx(t('livs-modern-geography-r01/country-terrain-177.tsv'))
RG=idx(t('livs-region-seat-site-r01/177-region-ledger.tsv'))
FIX=idx(t('livs-domestic-policy-r01/177-bounded-funding-adjustment-candidates.tsv'))
TIME=json.loads(read('livs-time-adopted-r01/standard.json'));assert TIME['year_days']==365 and TIME['real_minutes_per_world_day']==185
assert len(D)==177 and all(set(x)==set(D) for x in [L,C0,G,Q,T,RG,FIX])
# Country-level thermal proxy may be missing, only use as diagnostic, not actual crop yield.
hist=C.defaultdict(list)
for q in H:hist[q['country_id']].append(q)
auth={}
for l in (P/'priority-authored.txt').read_text().splitlines():
 c,a,b=l.split('|');auth[c]=(a.split(','),b)
assert len(auth)==35
population_by={c:int(L[c]['population_P0']) for c in D}
worldpop=sum(population_by.values())
world_alloc={sc:{k:alloc(bp(worldpop,v[k]),population_by) for k in ('employment_pop_bp','school_pop_bp','elder_pop_bp')} for sc,v in S['scenario'].items()}
country=[];industry=[];wages=[];labor=[];prices=[];baskets=[];finance=[];supply=[];tests=[];findings=[]
# Scenario quantities; annual physical meal counts are 3 per day, not all household expenditure.
basket_def=[
 ('home_meal','家庭食1食',330,876,'food',True),('prepared_meal','外食1食',800,219,'food',True),('drink','飲料1本',150,240,'food',True),
 ('rent','小型住宅家賃/月',55000,12,'rent',False),('water','上下水道/月',3500,12,'utility',True),('electric','電気/月',5500,12,'utility',True),('transit','公共交通片道',180,480,'transport',True),('communication','通信/月',3500,12,'service',True),('hygiene','日用品/月',4500,12,'goods',True),('clothing','衣類/月',4500,12,'goods',True),('leisure','娯楽/月',7000,12,'service',True)]
# Rent VAT separately excluded solely as scenario assumption, since taxable base not formally set.
def priority(co,x,g):
 text=x['industry_survey'];tags=[];notes=[]
 if co in auth:
  tags,detail=auth[co]
 else:
  if '農業・食品加工' in text:tags+=['AGR','FOOD'];notes+=['天水適地の農業・食品加工候補']
  if '海岸交流' in text:tags+=['LOG','RET'];notes+=['沿岸交流・地域商業候補' if int(g['open_ocean_contact_cells_4'])>0 else '沿岸案は海との直接接触なし。内陸輸送と商業へ限定検討']
  if '河川・湖' in text:tags+=['UTL','LOG'];notes+=['河川湖の水管理・輸送接続候補']
  if '都市商業' in text:tags+=['RET','MFG','LOG'];notes+=['都市商業・製造工程・物流候補']
  if '外部調達' in text:tags+=['UTL','LOG','RET'];notes+=['水・食料の外部調達契約・備蓄候補']
  if '共同サービス・修理' in text:tags+=['PER','GOV','BLD'];notes+=['共同生活サービス・修理・住宅維持']
  if '農林業調査' in text:tags+=['AGR','PER','LOG'];notes+=['農林業調査・生活物資の調達と修理']
  detail='、'.join(notes)
  assert tags,(co,text)
  tags=list(dict.fromkeys(tags))
 return tags,detail
def fi(co,k,actual,expect):
 tests.append(dict(country_id=co,test=k,observed=str(actual),expected=str(expect),passed=actual==expect))
for co,x in sorted(D.items()):
 g=G[co];l=L[co];q=Q[co];c0=C0[co];terrain=T[co]
 pop=int(l['population_P0']);urb=int(l['urban_P0']);assert pop==int(q['migration_candidate_total']) and urb==int(q['migration_candidate_urban'])
 assert x['name']==l['name']==g['LIVS_name']==q['livs_name'];assert l['currency_id']==c0['currency_id']
 area=F(str(q['design_land_km2']));dens=F(pop,1)/area;urban=F(urb,pop)
 landcoast=int(g['open_ocean_contact_cells_4']);island=g['physical_class']=='島嶼のみ';issue=c0['site_status']=='T6 unresolved'
 tags,detail=priority(co,x,g)
 # Candidate economic structures; not discovered shares. 13 base sectors, then boost known priorities.
 weights={k:F(v['base_weight_urban'])*urban+F(v['base_weight_rural'])*(1-urban) for k,v in sector.items()}
 if 'AGR' not in tags:weights['AGR']*=F(2,5)
 if '外部調達' in x['industry_survey']:weights['AGR']*=F(1,3)
 for i,k in enumerate(tags):weights[k]+=F(max(3,13-i*2))
 # geography only changes logistics priority not actual throughput
 if island:weights['LOG']+=4;weights['UTL']+=2
 if issue:weights['UTL']+=3;weights['BLD']+=3;weights['PER']+=2
 # industrial skill premium based solely on proposed activity portfolio, no claim of real country wage.
 wfactor=9300+int(urban*1000)+(450 if 'ADV' in tags else 0)+(250 if 'DIG' in tags else 0)
 # absolute price reference profile is scenario, not actual exchange.
 rem=0 if not island else min(1500,max(0,int(float(g['nearest_mainland_km'] or 0)*3)))
 logistics=10000+rem+(900 if island else 0)+(600 if not landcoast else 0)+(1000 if issue else 0)
 density_shift=0 if dens<50 else 600 if dens<150 else 1200 if dens<500 else 2200 if dens<1500 else 3400
 foodprice=10000+(logistics-10000)//2+(1200 if '外部調達' in x['industry_survey'] else 0)-(700 if 'AGR' in tags and 'FOOD' in tags else 0)
 pricef={'food':foodprice,'rent':9000+int(urban*1800)+density_shift,'utility':10000+(logistics-10000)//2+(300 if '外部調達' in x['industry_survey'] else 0),'transport':logistics,'goods':10000+(logistics-10000)*3//4,'service':wfactor}
 tx=pol['tax'][c0['tax']];lc=pol['local'][c0['local']];hc=pol['health'][c0['health']];ec=pol['education'][c0['education']];pc=pol['pension'][c0['pension']];uc=pol['unemployment'][c0['unemployment']]
 emp_bp=hc['payroll_employee']+pc['payroll_employee']+uc['payroll_employee'];empr_bp=hc['payroll_employer']+pc['payroll_employer']+uc['payroll_employer']
 priorlaw=FIX[co]; prior_cond=priorlaw['status']
 histx=sorted(hist[co],key=lambda a:a['region_id'])
 # exact per country demand proxies from prior 14-day P0, scaled preserving ratios (not actual available).
 water=round(F(int(q['water_L_14d'])*365,14));power=round(F(int(q['power_Wh_14d'])*365,14));meals=pop*365*3;rides=round(F(int(q['rides_14d'])*365,14))
 # explicit food output assumption: 22,000 meal eq gross / eligible agricultural worker/year, 15% loss;
 # forestry and fisheries are not inferred crop acres.
 ag_food_share=7000 if '農業' in x['industry_survey'] or '農漁業' in x['industry_survey'] else 4000 if '漁業' in x['industry_survey'] else 2500 if 'AGR' in tags else 1500
 if '外部調達' in x['industry_survey']:ag_food_share=min(ag_food_share,2000)
 # no verified actual facilities, ports or supply -- all production/price values below are conditional.
 base_country=None
 for scenario,s0 in S['scenario'].items():
  workers=world_alloc[scenario]['employment_pop_bp'][co];children=world_alloc[scenario]['school_pop_bp'][co];elder=world_alloc[scenario]['elder_pop_bp'][co];workingage=pop-children-elder;force=bp(workingage,s0['labor_participation_age_bp']);assert workers<=force;unemployment=force-workers
  jobs=alloc(workers,weights);wrows=[];job_groups=[];annual_wage=0;employer_social=0;gva=0;corp_profit=0;public_cost=C.Counter();public_jobs=0
  sector_wages={}
  for k,n in jobs.items():
   s=sector[k];grade_n=alloc(n,{j['id']:j['share_bp'] for j in S['grades']})
   # occupation salaries derived by sector and assumed wage factor.
   gsalary={j['id']:costprice(costprice(costprice(240000,wfactor),s['wage_bp']),j['wage_bp']*s0['wage_factor_bp']//10000) for j in S['grades']}
   pub=bp(n,s['public_bp']);private=n-pub;pub_grade=alloc(pub,{j['id']:grade_n[j['id']] for j in S['grades']}) if pub else {j['id']:0 for j in S['grades']}
   assert all(pub_grade[z]<=grade_n[z] for z in grade_n)
   payroll=0;pub_wage=0;priv_wage=0
   for gr,gn in grade_n.items():
    sal=gsalary[gr];job_groups.append((sal,gn));payroll+=sal*12*gn;pub_wage+=sal*12*pub_grade[gr];priv_wage+=sal*12*(gn-pub_grade[gr])
    wrows.append(dict(country_id=co,scenario=scenario,sector=k,grade=gr,workers=gn,public_workers=pub_grade[gr],monthly_wage_compare=sal,annual_wage_compare=sal*12*gn,actual_jobs=False,actual_currency=False))
   public_jobs+=pub;pub_employer=bp(pub_wage,empr_bp);priv_employer=bp(priv_wage,empr_bp)
   # Private gross value added is wage + employer contributions at baseline labor share, productivity sensitivity;
   # public GVA is employee compensation only (excluding operating inputs which are intermediate costs).
   priv_gva=max(priv_wage+priv_employer,(priv_wage+priv_employer)*s0['productivity_bp']//s['labor_share_bp'])
   # no-resource royalty arises automatically, depreciation before taxable surplus.
   dep=bp(priv_gva,s['depreciation_bp']);profit=max(0,priv_gva-priv_wage-priv_employer-dep);taxbase=bp(profit,7500)
   pub_cost=pub_wage+pub_employer+bp(pub_wage+pub_employer,s['ops_bp']);public_cost[k]+=pub_cost
   total_gva=priv_gva+pub_wage+pub_employer;sector_wages[k]=payroll
   annual_wage+=payroll;employer_social+=pub_employer+priv_employer;gva+=total_gva;corp_profit+=taxbase
   industry.append(dict(country_id=co,name=x['name'],scenario=scenario,sector=k,sector_ja=s['name'],priority=k in tags,workers=n,public_workers=pub,private_workers=private,share_bp=round(10000*n/workers),annual_payroll_compare=payroll,public_service_cost_compare=pub_cost,private_gva_compare=priv_gva,private_compensation_compare=priv_wage+priv_employer,public_gva_compare=pub_wage+pub_employer,private_depreciation_compare=dep,taxable_profit_compare=taxbase,example_jobs=s['jobs'],actual_capacity=False))
  wages.extend(wrows);M=weighted_med(job_groups);assert M>0 and sum(jobs.values())==workers
  assert annual_wage==sum(sal*12*n for sal,n in job_groups)
  labor.append(dict(country_id=co,name=x['name'],scenario=scenario,population_P0=pop,children=children,elder=elder,working_age=workingage,labor_force=force,employed_target=workers,unemployed_target=unemployment,nonparticipating_work_age=workingage-force,public_jobs_target=public_jobs,jobless_share_of_labor_force_pct=pct(F(unemployment,force)),median_monthly_wage_compare=M,mean_monthly_wage_compare=annual_wage//(workers*12),actual_employment=False))
  # Basket price index by product category; common unit quantity and annual basket. Exclude private rent (sensitivity).
  bsum=0;btax=0;sku={}
  for id,ja,base,qty,cat,taxable in basket_def:
   f=pricef[cat]
   if cat in ('food','goods','transport','utility'):f=f*s0['cost_factor_bp']//10000
   unit=costprice(base,f);tax=bp(unit,tx['vat']) if taxable else 0
   annual=(unit+tax)*qty;bsum+=annual;btax+=tax*qty;sku[id]=unit+tax
   prices.append(dict(country_id=co,name=x['name'],scenario=scenario,item_id=id,item_ja=ja,reference_pretax=base,assumed_factor_bp=f,unit_before_tax_compare=unit,tax_per_unit_compare=tax,unit_consumer_compare=unit+tax,annual_quantity=qty,annual_consumer_cost_compare=annual,actual_price=False,actual_currency=False))
  annual_pit=is_tax(M*12,tx['rates'],M);annual_emp=bp(M*12,emp_bp);net=M*12-annual_pit-annual_emp
  baskets.append(dict(country_id=co,name=x['name'],scenario=scenario,median_monthly_wage_compare=M,monthly_net_wage_compare=net//12,monthly_basket_compare=bsum//12,monthly_tax_in_basket_compare=btax//12,after_basket_monthly_compare=(net-bsum)//12,basket_share_net_pct=pct(F(bsum,net)),drink_price_compare=sku['drink'],prepared_meal_price_compare=sku['prepared_meal'],rent_monthly_compare=sku['rent'],local_currency_id=l['currency_id'],actual_salary_price=False))
  # National fiscal accounts: private/public economic value-add, no actual currency or GDP proof.
  pit=sum(is_tax(sal*12,tx['rates'],M)*n for sal,n in job_groups)
  emp_social=bp(annual_wage,emp_bp)
  # VAT on disposable wage consumption only; not assumed pension transfers, and rent exempt in this scenario.
  # Rent share from basket incl VAT, use 18% floor or 55% cap, all other consumption potentially VAT liable.
  vat_exempt_bp=max(1800,min(5500,round(sku['rent']*12*10000/bsum)))
  disposable=annual_wage-pit-emp_social;gross_cons=bp(disposable,s0['consumption_propensity_bp']);taxable_cons=bp(gross_cons,10000-vat_exempt_bp)
  vat=taxable_cons*tx['vat']//(10000+tx['vat']);corp=bp(corp_profit,tx['corporate'])
  # Asset proxy: pop / 2.5 households; 12-year annual reference rent capitalization, 55% taxable. Not assumed actual assessment.
  housing_units=pop*2//5;assessed=bp(housing_units*sku['rent']*12*12,5500);prop=bp(assessed,tx['property'])
  # Domestic tariff income and royalty zero in primary until actual route and taxable bases proven.
  import_share_bp=max(1000,min(6500,1500+(logistics-10000)*2+(1500 if '外部調達' in x['industry_survey'] else 0)))
  conditional_import_base=(taxable_cons-vat)*import_share_bp//10000
  indicative_tariff=bp(conditional_import_base,tx['tariff'])
  general_revenue=pit+vat+corp+prop;local=bp(general_revenue,lc['share_bp']);equal=bp(local,lc['equalization_bp'])
  he_rev=bp(annual_wage,hc['payroll_employee']+hc['payroll_employer']);pe_rev=bp(annual_wage,pc['payroll_employee']+pc['payroll_employer']);un_rev=bp(annual_wage,uc['payroll_employee']+uc['payroll_employer'])
  # Earmarked employer total computed using aggregate payroll (per-record rounding may differ minimally).
  # Service need: scenario demand vs provider workforce cost floor, never sum both; actual reservations etc remain unverified.
  utility_adjust=F(s0['cost_factor_bp'],10000)
  care_req=round(F(pop*M)*((F(hc['charge_M_bp'],10000)*4+F(17,100))*utility_adjust))
  # All residents eligible assumed, uniform per-capita cap here (no severity distribution); demand includes public and private providers.
  copay_total=min(bp(care_req,hc['copay']),pop*bp(M,hc['annual_cap_M_bp']))
  health_need=max(care_req-copay_total,public_cost['HLT'])
  education_req=round(F(children*M*12)*(F(105,100)/18+F(8,10)/30+F(75,1000)+F(4,100))*utility_adjust)
  education_need=max(education_req,public_cost['EDU'])
  pension_need=elder*12*min(bp(M,pc['cap_M_bp']),bp(M,pc['basic_M_bp']+pc['earnings_M_bp']))
  # Incidence separate from unemployment stock, no unknown overlap or double pay. Mean modeled claimant amount.
  assert s0['unemployment_incidence_bp'] in (800,400,200)
  unemp_need=bp(pop,s0['unemployment_incidence_bp'])*((bp(M,uc['floor_M_bp'])+bp(M,uc['cap_M_bp']))//2)*uc['max_months']
  admin_need=public_cost['GOV']+public_cost['UTL']+public_cost['LOG']
  # Additional reserve for shared emergency repairs (not actual defense/major infrastructure/debt).
  reserve=bp(pop*M,1500)
  health_transfer=max(0,health_need-he_rev);pension_transfer=max(0,pension_need-pe_rev);unemp_transfer=max(0,unemp_need-un_rev)
  general_need=education_need+admin_need+reserve+health_transfer+pension_transfer+unemp_transfer
  balance=general_revenue-general_need
  finance.append(dict(country_id=co,name=x['name'],scenario=scenario,unit='comparison_Lyn_not_actual_currency',population=pop,median_wage=M,GVA_candidate=gva,annual_payroll=annual_wage,employer_social_cost=employer_social,PIT=pit,VAT=vat,corporate_tax=corp,property_tax=prop,taxable_profit_base=corp_profit,property_assessment_base=assessed,vat_exempt_bp=vat_exempt_bp,actual_tariff=0,conditional_tariff_sensitivity=indicative_tariff,resource_royalty=0,general_revenue=general_revenue,central_after_local=general_revenue-local,local_allocation=local,equalization_subset=equal,health_earmarked=he_rev,pension_earmarked=pe_rev,unemployment_earmarked=un_rev,health_demand_net_candidate=care_req-copay_total,public_health_cost_floor=public_cost['HLT'],health_need=health_need,education_demand_candidate=education_req,public_education_cost_floor=public_cost['EDU'],education_need=education_need,pension_need=pension_need,unemployment_need=unemp_need,admin_and_public_network_cost=admin_need,repair_reserve=reserve,public_general_transfer_health=health_transfer,public_general_transfer_pension=pension_transfer,public_general_transfer_unemployment=unemp_transfer,general_need=general_need,balance=balance,balance_per_capita_month_wage_ratio=rnd(F(balance,pop*M)),nonnegative_candidate=balance>=0,actual_revenue_verified=False,actual_budget_verified=False))
  # Food supply sensitivity. We cannot count actual harvest, routes or usable water.
  foodjobs=bp(jobs['AGR'],ag_food_share);gross=foodjobs*22000*s0['food_yield_bp']//10000;netfood=bp(gross,8500)
  supply.append(dict(country_id=co,name=x['name'],scenario=scenario,annual_food_meals_required=meals,food_worker_target=foodjobs,annual_gross_food_meal_eq_proxy=gross,loss_bp=1500,annual_net_food_meal_eq_proxy=netfood,food_deficit_meal_eq_proxy=max(0,meals-netfood),food_surplus_meal_eq_proxy=max(0,netfood-meals),annual_water_L_demand_proxy=water,annual_power_Wh_demand_proxy=power,annual_rides_demand_proxy=rides,actual_food_output_verified=False,actual_water_verified=False,actual_energy_verified=False,actual_transport_verified=False))
  fi(co,scenario+'_population_partition',children+elder+workers+unemployment+workingage-force,pop)
  fi(co,scenario+'_job_assignment',sum(jobs.values()),workers);fi(co,scenario+'_wage_group_assignment',sum(j['workers'] for j in wrows),workers)
  fi(co,scenario+'_public_private_worker_partition',sum(j['public_workers'] for j in wrows)+sum(j['workers']-j['public_workers'] for j in wrows),workers)
  fi(co,scenario+'_general_receipt_split',local+(general_revenue-local),general_revenue)
  fi(co,scenario+'_profit_nonnegative',corp_profit>=0,True)
  fi(co,scenario+'_gva_minimum_compensation',gva>=annual_wage+employer_social,True)
  fi(co,scenario+'_vat_inclusive',vat+(taxable_cons-vat),taxable_cons)
  fi(co,scenario+'_food_net_gap',netfood+max(0,meals-netfood)-max(0,netfood-meals),meals)
  fi(co,scenario+'_health_floor',health_need>=max(care_req-copay_total,public_cost['HLT']),True)
  fi(co,scenario+'_education_no_double_bill',education_need,max(education_req,public_cost['EDU']))
  fi(co,scenario+'_no_unverified_royalty_tariff',general_revenue,pit+vat+corp+prop)
  fi(co,scenario+'_unemployment_incidence_at_most_8pct',bp(pop,s0['unemployment_incidence_bp'])<=bp(pop,800),True)
  if scenario=='BASE':
   primary=sorted(jobs,key=lambda z:(-jobs[z],z))[:3]
   base_country=dict(country_id=co,name=x['name'],region=RG[co]['proposed_label'],population_P0=pop,urban_P0=urb,area_km2=round(float(area),3),density_diagnostic=round(float(dens),3),industry_source=x['industry_survey'],priority_sectors=';'.join(tags),country_industry_proposal=detail,life_history_anchor=histx[0]['name'] if histx else '',life_history_practice_candidate=histx[0]['practice'] if histx else '',terrain_median_height_m=terrain['current_median_height_m'],physical_class=g['physical_class'],ocean_contact_cells=landcoast,nearest_mainland_km=g['nearest_mainland_km'],T6_candidate_status=c0['site_status'],top3_worker_sectors=';'.join(primary),employment_target=workers,median_monthly_wage_compare=M,price_basket_month_compare=bsum//12,net_wage_month_compare=net//12,after_basket_month_compare=(net-bsum)//12,local_currency_id=l['currency_id'],local_currency_code=l['currency_code'],GVA_compare_per_capita=gva//pop,annual_general_balance_compare=balance,baseline_normalized_balance=round(float(F(balance,pop*M)),6),old_abstract_tax_adjustment_status=prior_cond,food_deficit_proxy=max(0,meals-netfood),food_surplus_proxy=max(0,netfood-meals),actual_economy_verified=False,actual_currency_verified=False)
 assert base_country;country.append(base_country)
 if issue:findings.append(dict(country_id=co,kind='site_unresolved',reason='8国のT6未成立。条件付雇用計画・物価仮定のみ、生活供給不可と区別'))
 if '海岸交流' in x['industry_survey'] and not landcoast or co in ('N13','N16'):findings.append(dict(country_id=co,kind='no_ocean_contact',reason='旧沿岸/港湾表現は海の直接接触なし。国内陸路・商業候補のみに限定。海港未確認'))
 if '資源調査' in x['industry_survey'] or '鉱物調査' in x['industry_survey']:findings.append(dict(country_id=co,kind='resource_survey_only',reason='採掘・鉱床・資源収益は未成立。調査人材のみ候補'))
 if '外部調達' in x['industry_survey']:findings.append(dict(country_id=co,kind='external_supply_priority',reason='外部調達需要を優先するが国境・輸送・実供給量は未検証'))
wr('177-country-economy-candidates.tsv',country);wr('6903-sector-employment-candidates.tsv',industry);wr('27612-wage-grade-candidates.tsv',wages);wr('531-labor-market-candidates.tsv',labor);wr('5841-item-price-candidates.tsv',prices);wr('531-household-basket-candidates.tsv',baskets);wr('531-national-fiscal-candidates.tsv',finance);wr('531-supply-demand-diagnostics.tsv',supply);wr('economy-specific-findings.tsv',findings);wr('synthetic-economic-invariants.tsv',tests)
assert len(industry)==177*3*13 and len(wages)==len(industry)*4 and len(prices)==177*3*11 and len(finance)==len(labor)==len(baskets)==len(supply)==531
assert all(x['passed'] for x in tests)
# Country fiscal adjustment sensitivity on new base, rederive tax increases with same worker distribution, not original normalized stress.
adj=[]
for c,x in sorted(D.items()):
 l=L[c];tx=pol['tax'][C0[c]['tax']];prior=FIX[c];f=next(y for y in finance if y['country_id']==c and y['scenario']=='BASE')
 # Recalculate PIT in exact worker population using previous bounded alternative, not claim enactment.
 w=[y for y in wages if y['country_id']==c and y['scenario']=='BASE']
 # Recompute opt-in old rate alternative from actual scenario model; preserve current rates. VAT consumption propensity then recalculated.
 r1=list(map(int,prior['candidate_marginal_rates_bp'].split(';')))
 p1=sum(is_tax(y['monthly_wage_compare']*12,r1,f['median_wage'])*y['workers'] for y in w)
 corp1=bp(f['taxable_profit_base'],int(prior['candidate_corporate_bp']));prop1=bp(f['property_assessment_base'],int(prior['candidate_property_bp']))
 # Reconstruct taxable consumption fraction from basket to recompute VAT-inclusive receipts, no tariff.
 b=next(y for y in baskets if y['country_id']==c and y['scenario']=='BASE')
 p=f['annual_payroll'];emp=bp(p,pol['health'][C0[c]['health']]['payroll_employee']+pol['pension'][C0[c]['pension']]['payroll_employee']+pol['unemployment'][C0[c]['unemployment']]['payroll_employee'])
 basketannual=sum(y['annual_consumer_cost_compare'] for y in prices if y['country_id']==c and y['scenario']=='BASE')
 rent=next(y['annual_consumer_cost_compare'] for y in prices if y['country_id']==c and y['scenario']=='BASE' and y['item_id']=='rent')
 exempt=max(1800,min(5500,round(rent*10000/basketannual)))
 cons1=bp(bp(p-p1-emp,S['scenario']['BASE']['consumption_propensity_bp']),10000-exempt)
 vat1=cons1*int(prior['candidate_VAT_bp'])//(10000+int(prior['candidate_VAT_bp']))
 alt_rev=p1+vat1+corp1+prop1;alt_bal=alt_rev-f['general_need']
 # No new fiscal law enacted; using the previous bounded sensitivity only.
 adj.append(dict(country_id=c,name=x['name'],prior_abstract_status=prior['status'],new_base_balance=f['balance'],prior_alternative_balance=alt_bal,new_base_deficit=f['balance']<0,prior_alternative_deficit=alt_bal<0,prior_alt_tax_rates_changed=False,need_additional_fiscal_design=alt_bal<0,actual_funding=False))
wr('177-prior-tax-alternative-recheck.tsv',adj)
# Assess service viability without inventing actual additional output or changing law.
# This is a bounded comparison: fiscal proposal + private productivity threshold +
# 10% overhead savings on admin service inputs only; no salary, health, education, or pension cuts.
funding=[]
for co,x in sorted(D.items()):
 f=next(y for y in finance if y['country_id']==co and y['scenario']=='BASE');tx=pol['tax'][C0[co]['tax']]
 w=[y for y in wages if y['country_id']==co and y['scenario']=='BASE']
 sect=[y for y in industry if y['country_id']==co and y['scenario']=='BASE']
 emp_bp=sum(pol[k][C0[co][k]]['payroll_employee'] for k in ['health','pension','unemployment'])
 def rev(rates,vat_rate,corp_rate,prop_rate,gva_factor=10000):
  pit=sum(is_tax(y['monthly_wage_compare']*12,rates,f['median_wage'])*y['workers'] for y in w)
  employee=bp(f['annual_payroll'],emp_bp);cons=bp(bp(f['annual_payroll']-pit-employee,S['scenario']['BASE']['consumption_propensity_bp']),10000-f['vat_exempt_bp'])
  vat=cons*vat_rate//(10000+vat_rate)
  # Recompute annual private profits under fixed staffing/payroll/producer prices; increased GVA needs real productive output and demand.
  profit=0
  for y in sect:
   gv=max(y['private_compensation_compare'],bp(y['private_gva_compare'],gva_factor))
   dep=bp(gv,sector[y['sector']]['depreciation_bp'])
   profit+=bp(max(0,gv-y['private_compensation_compare']-dep),7500)
  return pit+vat+bp(profit,corp_rate)+bp(f['property_assessment_base'],prop_rate)
 orig=[*tx['rates']];r1=[r+(0,200,400,600,800)[i] for i,r in enumerate(orig)]
 v1=tx['vat']+300;c1=tx['corporate']+400;p1=tx['property']+40
 assert rev(orig,tx['vat'],tx['corporate'],tx['property'])==f['general_revenue']
 alt=rev(r1,v1,c1,p1);need=f['general_need']
 # Maximum saving is only the nonwage overhead subset on admin/utility/transport public provision.
 overhead=sum(y['public_service_cost_compare']-y['public_gva_compare'] for y in sect if y['sector'] in ['GOV','UTL','LOG'])
 saving=bp(overhead,1000)
 # Output threshold in 1% increments. Show bounded 40% case, and threshold search through 100%.
 req=None
 for bump in range(0,101):
  if rev(r1,v1,c1,p1,10000+bump*100)>=need-saving:req=bump;break
 mixed=rev(r1,v1,c1,p1,14000)-(need-saving)
 taxonly=alt-need
 curr_salary=f['median_wage'];base_med=is_tax(curr_salary*12,orig,curr_salary)//12;alt_med=is_tax(curr_salary*12,r1,curr_salary)//12
 funding.append(dict(country_id=co,name=x['name'],current_base_balance=f['balance'],tax_package_marginal_rates_bp=';'.join(map(str,r1)),tax_package_VAT_bp=v1,tax_package_corporate_bp=c1,tax_package_property_bp=p1,tax_package_balance=taxonly,median_month_income_tax_increase_compare=alt_med-base_med,conditional_admin_overhead_saving=saving,mixed_plus40pct_private_value_added_balance=mixed,minimum_extra_private_GVA_pct_in_1pct_steps_under_package_and_saving='' if req is None else req,threshold_found_through_100pct=req is not None,actual_policy_adopted=False,actual_productivity_demonstrated=False))
wr('177-fiscal-closure-threshold-candidates.tsv',funding)
# Food: derive global break-even yield as a necessary aggregate condition, not a proof of farms or trade.
foodbase=[x for x in supply if x['scenario']=='BASE'];world_need=sum(x['annual_food_meals_required'] for x in foodbase);worker_sum=sum(x['food_worker_target'] for x in foodbase)
def available(y):return sum(bp(x['food_worker_target']*y,8500) for x in foodbase)
lo,hi=0,1000000
while lo<hi:
 mid=(lo+hi)//2
 if available(mid)>=world_need:hi=mid
 else:lo=mid+1
threshold=lo;assert available(threshold)>=world_need and available(threshold-1)<world_need
food=[]
for x in foodbase:
 n=x['food_worker_target'];q=x['annual_food_meals_required']; net=bp(n*36000,8500)
 food.append(dict(country_id=x['country_id'],name=x['name'],food_workers_candidate=n,annual_food_demand=q,base_22000_gross_net=x['annual_net_food_meal_eq_proxy'],target_36000_gross_net=net,required_import_meal_eq_at36000=max(0,q-net),potential_export_meal_eq_at36000=max(0,net-q),local_self_supply_gross_yield_threshold=math.ceil(F(q*10000,n*8500)) if n else '',actual_food_trade_verified=False,actual_harvest_verified=False))
wr('177-food-yield-and-import-thresholds.tsv',food)
# Family and lower-income affordability comparison with one common basket and same country tax rules.
family=[]
for co,x in sorted(D.items()):
 f=next(y for y in finance if y['country_id']==co and y['scenario']=='BASE');m=f['median_wage']
 tax=pol['tax'][C0[co]['tax']]
 emp=sum(pol[z][C0[co][z]]['payroll_employee'] for z in ['health','pension','unemployment'])
 ww=[y for y in wages if y['country_id']==co and y['scenario']=='BASE']
 # Weighted 10th percentile, literal distribution not assumed income.
 ww=sorted(ww,key=lambda z:z['monthly_wage_compare']);tot=sum(z['workers'] for z in ww);cum=0;low=0
 for z in ww:
  cum+=z['workers']
  if cum*10>=tot:low=z['monthly_wage_compare'];break
 pr=[y for y in prices if y['country_id']==co and y['scenario']=='BASE']
 adult=sum(y['annual_consumer_cost_compare'] for y in pr)
 multipliers={'home_meal':270,'prepared_meal':230,'drink':230,'rent':125,'water':155,'electric':155,'transit':200,'communication':200,'hygiene':230,'clothing':230,'leisure':180}
 fam=sum(y['annual_consumer_cost_compare']*multipliers[y['item_id']]//100 for y in pr)
 for case,salaries,children,basket in [('entry_single',[low],0,adult),('median_single',[m],0,adult),('family_2adult_1child_one_wage',[m],1,fam),('family_2adult_1child_two_wages',[m,low],1,fam)]:
  annual=sum(salaries)*12;pit=max(0,sum(is_tax(z*12,tax['rates'],m) for z in salaries)-bp(m*12,tax['child_credit_A_bp'])*min(children,2));ins=bp(annual,emp);net=annual-pit-ins
  family.append(dict(country_id=co,name=x['name'],scenario=case,monthly_gross_compare=sum(salaries),monthly_net_compare=net//12,monthly_basket_compare=basket//12,after_basket_monthly_compare=(net-basket)//12,child_count=children,includes_housing_food_utilities_transport_daily_items=True,excludes_actual_school_health_extra=True,actual_currency=False,actual_affordability_verified=False))
wr('708-household-income-family-comparisons.tsv',family)
# Living cost thresholds for each country. Do not set a mandatory wage or unfunded benefit.
aff=[]
for co,x in sorted(D.items()):
 f=next(y for y in finance if y['country_id']==co and y['scenario']=='BASE');m=f['median_wage']
 tx=pol['tax'][C0[co]['tax']];emp=sum(pol[z][C0[co][z]]['payroll_employee'] for z in ['health','pension','unemployment'])
 def net(sal,child):
  annual=sal*12;pit=max(0,is_tax(annual,tx['rates'],m)-bp(m*12,tx['child_credit_A_bp'])*child)
  return annual-pit-bp(annual,emp)
 pr=[y for y in prices if y['country_id']==co and y['scenario']=='BASE']
 adult=sum(y['annual_consumer_cost_compare'] for y in pr)
 fam=sum(y['annual_consumer_cost_compare']*{'home_meal':270,'prepared_meal':230,'drink':230,'rent':125,'water':155,'electric':155,'transit':200,'communication':200,'hygiene':230,'clothing':230,'leisure':180}[y['item_id']]//100 for y in pr)
 def minimum(basket,child):
  lo,hi=0,10*m
  while lo<hi:
   mid=(lo+hi)//2
   if net(mid,child)>=basket:hi=mid
   else:lo=mid+1
  assert net(lo,child)>=basket and net(lo-1,child)<basket
  return lo
 target=minimum(adult,0);family_target=minimum(fam,1);legal=bp(m,4500)
 # Lower-cost housing and essentials as conditional scenario (not assumed available).
 rent=next(y['annual_consumer_cost_compare'] for y in pr if y['item_id']=='rent')
 food_cost=sum(y['annual_consumer_cost_compare'] for y in pr if y['item_id'] in ['home_meal','prepared_meal','drink'])
 discounted=adult-bp(rent,2500)-bp(food_cost,1000)
 aff.append(dict(country_id=co,name=x['name'],reference_median_month_wage=m,existing_minimum_wage_draft_045M=legal,single_gross_threshold_compare=target,single_gross_threshold_M_ratio=rnd(F(target,m)),two_adults_one_child_single_wage_gross_threshold_compare=family_target,family_threshold_M_ratio=rnd(F(family_target,m)),single_shortfall_at_existing_minimum_month_compare=max(0,math.ceil(F(adult-net(legal,0),12))),family_shortfall_at_median_single_wage_month_compare=max(0,math.ceil(F(fam-net(m,1),12))),conditional_discounted_basket_single_threshold=minimum(discounted,0),actual_subsidy_adopted=False,actual_lower_cost_housing_verified=False))
wr('177-living-wage-and-family-support-thresholds.tsv',aff)
# Market and job mechanism fixtures: finite inventory, no free supply at higher prices;
# displayed market quote and accepted contract are distinct.
mt=[]
def market(stock,need,price,demand,accepted,available_funds):
 quote=(price*10500+9999)//10000 if demand>stock else bp(price,9500) if demand*2<stock else price
 if not accepted:return stock,available_funds,0,'quote_only',quote
 if stock<need:return stock,available_funds,0,'out_of_stock',quote
 if available_funds<need*quote:return stock,available_funds,0,'insufficient_funds',quote
 return stock-need,available_funds-need*quote,need,'committed',quote
for co,x in sorted(D.items()):
 q=next(y for y in prices if y['country_id']==co and y['scenario']=='BASE' and y['item_id']=='prepared_meal')['unit_consumer_compare']
 cases=[('normal',10,2,8,True,q*3,8,'committed'),('quote_only',10,2,12,False,q*3,10,'quote_only'),('shortage',1,2,12,True,q*3,1,'out_of_stock'),('funds',10,2,8,True,q,10,'insufficient_funds')]
 for tag,stock,n,demand,accepted,money,expected_stock,expected_status in cases:
  actual=market(stock,n,q,demand,accepted,money)
  mt.append(dict(country_id=co,scenario=tag,initial_stock=stock,requested=n,price_before=q,posted_quote=actual[4],remaining_stock=actual[0],remaining_funds=actual[1],items_transferred=actual[2],expected_status=expected_status,result=actual[3],passed=actual[0]==expected_stock and actual[3]==expected_status and money-actual[1]==actual[2]*actual[4]))
assert all(x['passed'] for x in mt)
wr('708-market-inventory-fixtures.tsv',mt)
# Country supply chain candidates preserve exact dossier context and priority industry;
# site, resource, port and facility still need validation.
market_chains=[]
product={
'AGR':('青果・穀物・地域の農林水産物','適地・水・種苗/動物・作業者・季節','集荷・保存・加工・市場'),
'FOOD':('保存食・加工食品・地域素材','原料実在・加工設備・食の衛生','包装・保冷・小売'),
'MFG':('道具・家具・汎用機械・工芸品','材料・設備・部品・熟練者','修理・販売・工房・工場'),
'ADV':('電子・精密部品・医薬製品候補','品質試験・部品・研究人材・電力','組立・検査・企業調達'),
'BLD':('住宅改修・設備・地域建材','土地許可・地盤・材料・施工能力','住宅・公共施設・工房'),
'UTL':('給水・配電・環境観測サービス','水源・発電・設備・容量・許可','管路/設備・施設・請求'),
'LOG':('旅客・集配送・倉庫サービス','路線/港の実形状・輸送能力・許可','運行・積込・到着・倉庫'),
'RET':('飲食・宿泊・地域商業・観光サービス','実商品・在庫・店舗・人材・来訪','購入・予約・顧客体験'),
'DIG':('通信・映像・ソフトウェア・金融サービス','人材・電力・通信・権利・契約','配信・利用・企業/個人契約'),
'EDU':('職業訓練・研究・教育プログラム','教員・施設・定員・学期・教材','在籍・授業・資格・研究成果'),
'HLT':('診療・予防・介護・福祉サービス','医療機関・資格・人員・予算・設備','受診予約・回復・給付'),
'GOV':('共同窓口・消防救急・行政サービス','法版・権限・人員・予算・施設','受理・処理・監査・復旧'),
'PER':('修理・美容・地域文化・スポーツ施設','用具・担当者・施設・契約','予約・修理・サービス提供')}
for c,x in sorted(D.items()):
 u=next(y for y in country if y['country_id']==c);ts=u['priority_sectors'].split(';')
 for k in ts:
  # agriculture on island/highland remains conditional; direct sea transport cannot be inferred from prior survey.
  pr,inp,out=product[k]
  if k=='LOG' and u['ocean_contact_cells']==0:pr='内陸の旅客・集配送・倉庫サービス';inp='実陸経路・許可・車両・輸送枠'
  if k=='UTL' and ('資源調査' in x['industry_survey'] or '鉱物調査' in x['industry_survey']):pr='給水・環境観測・資源調査サービス（採掘なし）'
  market_chains.append(dict(country_id=c,name=x['name'],sector=k,country_priority_source=x['industry_survey'],local_design_context=u['country_industry_proposal'],life_history_anchor=u['life_history_anchor'],proposed_market_output=pr,required_inputs_and_permissions=inp,downstream=out,actual_production=False,actual_trade=False))
wr('country-priority-market-chains.tsv',market_chains)
a={'countries':len(country),'sectors':len(sector),'sector_scenarios':len(industry),'wage_grade_scenarios':len(wages),'price_item_scenarios':len(prices),'labor_scenarios':len(labor),'fiscal_scenarios':len(finance),'household_scenarios':len(baskets),'supply_scenarios':len(supply),'checks':len(tests),'passes':sum(x['passed'] for x in tests),'base_world_employment_target':sum(x['employed_target'] for x in labor if x['scenario']=='BASE'),'population_P0':sum(x['population_P0'] for x in country),'urban_P0':sum(x['urban_P0'] for x in country),'scenario_deficit':{sc:sum(x['scenario']==sc and not x['nonnegative_candidate'] for x in finance) for sc in S['scenario']},'scenario_food_shortage':{sc:sum(x['scenario']==sc and x['food_deficit_meal_eq_proxy']>0 for x in supply) for sc in S['scenario']},'family_comparison_cases':len(family),'min_wage_draft_household_shortage':sum(x['single_shortfall_at_existing_minimum_month_compare']>0 for x in aff),'family_shortage_by_case':{k:sum(x['scenario']==k and x['after_basket_monthly_compare']<0 for x in family) for k in ['entry_single','median_single','family_2adult_1child_one_wage','family_2adult_1child_two_wages']},'market_fixtures':len(mt),'market_fixtures_pass':sum(x['passed'] for x in mt),'priority_market_chains':len(market_chains),'scenario_household_shortage':{sc:sum(x['scenario']==sc and x['after_basket_monthly_compare']<0 for x in baskets) for sc in S['scenario']},'base_prior_tax_alternative_deficit':sum(x['prior_alternative_deficit'] for x in adj),'new_tax_package_deficit':sum(x['tax_package_balance']<0 for x in funding),'mixed_40pct_output_deficit':sum(x['mixed_plus40pct_private_value_added_balance']<0 for x in funding),'mixed_threshold_through_100pct':sum(x['threshold_found_through_100pct'] for x in funding),'food_workers_base':worker_sum,'world_food_meals_required':world_need,'global_food_gross_yield_threshold':threshold,'global_food_36000_net':available(36000),'food_36000_import_need':sum(x['required_import_meal_eq_at36000'] for x in food),'food_36000_potential_export':sum(x['potential_export_meal_eq_at36000'] for x in food),'food_36000_import_countries':sum(x['required_import_meal_eq_at36000']>0 for x in food),'base_actual_food_output_verified':0,'base_actual_economy_verified':0,'actual_currency_valuation_verified':False,'production_authorization':False,'findings':dict(C.Counter(x['kind'] for x in findings))}
(P/'audit.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n');(P/'source-hashes.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2)+'\n');print(json.dumps(a,ensure_ascii=False,indent=2))
