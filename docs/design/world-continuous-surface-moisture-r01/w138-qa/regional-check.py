D=ROOT/'w138-district';F=ROOT/'w138-food'
if (D/'regional-results.json').exists():
 j=read(D/'regional-results.json');st=sha(F/'daily.csv.gz');ck('regional exact food daily source',j['source_sha256']['daily.csv.gz']==st,st)
 import pandas as pd
 m=pd.read_csv(D/'regional-mapping.csv',keep_default_na=False);f=pd.read_csv(F/'daily.csv.gz',keep_default_na=False);f=f[(f.country_id=='P147') & (f.day<=112)];f=f.set_index(['scenario','day']);l=pd.read_csv(D/'regional-ledger.csv.gz',keep_default_na=False);day=pd.read_csv(D/'regional-daily.csv',keep_default_na=False);me=pd.read_csv(D/'regional-meals.csv.gz',keep_default_na=False);p=pd.read_csv(D/'regional-meal-plans.csv.gz',keep_default_na=False);rr=pd.read_csv(D/'regional-reservations.csv.gz',keep_default_na=False)
 ck('regional mapping row counts',len(m)==len(j['source_scenarios'])*112 and not m.duplicated(['regional_scenario','day']).any())
 def quota(r,d,s,b):
  frac=min(1,max(0,float(r[s])/float(r[d]))) if float(r[d]) else 0
  return (round(b*frac) if abs(frac-1)<1e-7 else math.floor(b*frac)),frac
 for _,r in m.iterrows():
  key=(r.regional_scenario,int(r.day)+1);x=f.loc[key];pre='regional '+r.regional_scenario+' day '+str(r.day)
  g,gf=quota(x,'cereal_demand_t','cereal_consumed_t',3200);w,wf=quota(x,'gross_household_water_demand_m3','gross_household_water_served_m3',200);total=x.local_capture_m3+x.external_water_m3;road=min(1,max(0,x.external_water_m3/total)) if total>0 and x.water_trucks>0 else 0;tr=math.floor(w*road)
  ck(pre+' daily source actual matched',g==r.grain_g and w-tr==r.water_pipe_l and tr==r.water_tanker_l and abs(gf-r.grain_served_fraction)<1e-8 and abs(wf-r.life_water_served_fraction)<1e-8 and x.hydro_source==r.hydro_source and r.actual_capacity=='')
  if x.pulse_demand_t!='':
   g,gf=quota(x,'pulse_demand_t','pulse_consume_t',480);o,of=quota(x,'oil_demand_t','oil_consume_t',200);ck(pre+' exact pulse oil source',g==r.pulse_g and o==r.oil_g and abs(gf-float(r.pulse_served_fraction))<1e-8 and abs(of-float(r.oil_served_fraction))<1e-8)
 for a in j['summary']:
  name=a['scenario'];q=day[day.scenario==name];x=l[(l.scenario==name)&(l.status=='ok')];mm=me[me.scenario==name];r0=rr[rr.scenario==name];pp=p[p.scenario==name]
  ck(name+' regional d0...dN continuity',list(q.day)==list(range(a['days'])) and len(r0)==a['days']*41 and not r0.reservation_id.duplicated().any())
  ck(name+' regional finite stock summaries',all(x==a['end'][u]+a['consumed'].get(u,0) for u,x in a['initial'].items()))
  kk=['meal_id','actor','day','slot','place','kitchen'];ck(name+' regional meal plans unchanged',len(mm)==len(pp)==a['individual_total'] and set(map(tuple,mm[kk].values))==set(map(tuple,pp[kk].values)) and not mm.meal_id.duplicated().any())
  ck(name+' regional no source days early',all(int(r.source.rsplit(':',1)[1])==r.day for _,r in x[x.action.isin(['daily-regional-input-release','daily-grocery-release'])].iterrows()))
  ck(name+' regional consumed ingredient exact mass',sum(mm.loc[mm.status=='fulfilled','grain_g'])==sum(x.loc[(x.action=='individual-consume')&(x.unit=='cereal_g'),'quantity']))
 pending('regional actual country/district allocation and traceable farms','fraction mapping only, no nation assignment, source rights or actual regional food capacity')
else:pending('regional output absent','producer running')
