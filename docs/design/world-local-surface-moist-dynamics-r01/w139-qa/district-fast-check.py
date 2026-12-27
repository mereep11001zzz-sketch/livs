D=ROOT/'w139-district'
if (D/'results.json').exists():
 import pandas as pd
 z=read(D/'results.json');m=pd.read_csv(D/'individual-meals.csv.gz',keep_default_na=False);p=pd.read_csv(D/'meal-plan.csv.gz',keep_default_na=False);l=pd.read_csv(D/'ledger.csv.gz',keep_default_na=False);v=pd.read_csv(D/'vehicles.csv.gz',keep_default_na=False);c=pd.read_csv(D/'clinical-cases.csv',keep_default_na=False)
 keys=['scenario','meal_id','actor','day','slot','place','kitchen'];ck('district fixed all planned identity rows',len(m)==len(p) and not m.duplicated(['scenario','meal_id']).any() and set(map(tuple,m[keys].values))==set(map(tuple,p[keys].values)),len(m))
 ck('district global time exact',((l.day*1440+l.minute)*60000000==l.world_us).all(),len(l))
 for a in z['summary']:
  n=a['scenario'];q=m[m.scenario==n];s=q[q.status=='fulfilled'];cc=c[c.scenario==n];ll=l[(l.scenario==n)&(l.status=='ok')];vv=v[v.scenario==n]
  ck(n+' group servings count and recipe',len(q)==a['individual_total'] and len(s)==a['individual_ok'] and (s.grain==s.grain_g).all() and (s.protein_g.isin([20,50])).all() and (s.vegetable_g==80).all() and (s.fruit_g==50).all() and (s.oil==s.oil_g).all() and (s.water_l==1).all() and (s.energy_wh==15).all())
  ck(n+' recipient served per actor',all(sum(s.actor==k)==x['ok'] and sum((q.actor==k)&(q.status=='blocked'))==x['blocked'] for k,x in a.get('per_person',{}).items()))
  ck(n+' clinic original and eventual totals',len(cc)==a['days'] and sum(cc.initial=='blocked')==a['clinic_initial_fail'] and sum(cc.eventual=='rebooked_fulfilled')==a['clinic_rebooked'])
  ck(n+' vehicle IDs and per trip capacities',not vv.vehicle_id.duplicated().any() and (vv.quantity<=vv.capacity).all())
  ck(n+' grocery truck mass reconciles',sum(vv.loc[vv.kind=='grocery','quantity'])==sum(ll.loc[ll.action=='grocery-delivery','quantity']))
  ck(n+' summary finite conservation arithmetic',all(x==a['end'][k]+a['consumed'].get(k,0) for k,x in a['initial'].items()))
 pending('district full chronological and regional-source replay','fixed food and clinical outputs available; only direct independent fast ledger checks at freeze')
if (D/'allocation.csv.gz').exists():
 alloc=pd.read_csv(D/'allocation.csv.gz',keep_default_na=False);N=pd.read_csv(D/'daily-group-proxies.csv.gz',keep_default_na=False);rr=pd.read_csv(D/'reservations.csv.gz',keep_default_na=False);S={x['scenario']:x for x in z['summary']};cfg=z['scenario_inputs']
 ck('district eight actors per case exact',all(len(x.actor.unique())==8 for _,x in m.groupby('scenario')) and all(len(x.actor.unique())==8 for _,x in rr.groupby('scenario')))
 ck('district reserve stock equal initial group mass',all(S['DEFICIT_STORAGE']['initial'][g]==S['DEFICIT_STORAGE_RESERVE']['initial'][g]==S['ROTATION_STORAGE_RESERVE']['initial'][g] for g in ['protein_chilled_g','pulse_dry_g','veg_fresh_g','veg_preserved_g','fruit_fresh_g','fruit_preserved_g','oil_g']))
 for n,s in S.items():
  mm=m[m.scenario==n];g=mm[mm.status=='fulfilled'];a=alloc[alloc.scenario==n];L=l[(l.scenario==n)&(l.status=='ok')];d=mm.groupby(['actor','day']).status.apply(lambda x:sum(x=='fulfilled'));t=g.groupby('actor').size().reindex(mm.actor.unique(),fill_value=0)
  ck(n+' independent person min/max/zero meal-days',int(t.min())==s['person_min'] and int(t.max())==s['person_max'] and int(sum(d==0))==s['zero_meal_persondays'],{'min':int(t.min()),'max':int(t.max()),'zero':int(sum(d==0))})
  ck(n+' actual 24 meals/day and 41 plan reservations',len(mm)==24*s['days'] and len(rr[rr.scenario==n])==41*s['days'])
  ck(n+' no abstract meal duplication',not any(L.action.isin(['cereal-ration-proxy','planned-cook','next-day-prep','supplemental-meal-budget-not-actor'])))
  ck(n+' reserve release exact',sum(L.loc[L.action=='reserve-release','quantity'])==s['reserve_released_g'] and all(int(q.source.rsplit(':',1)[1])==q.day for _,q in L[L.action=='reserve-preposition'].iterrows()))
  if n.startswith('DEFICIT'):
   ck(n+' one unique allocation per intended meal',len(a)==len(mm) and not a.meal_id.duplicated().any() and set(a.meal_id)==set(mm.meal_id))
   ck(n+' actual fulfilled food only allocated bundle',set(g.meal_id)<=set(a.loc[a.allocated==True,'meal_id']))
   # Prior misses are accumulation of actual prior-day failed portions, not planning grant fairness alone.
   miss=mm.assign(blocked=mm.status!='fulfilled').groupby(['actor','day']).blocked.sum().groupby(level=0).cumsum().groupby(level=0).shift(1,fill_value=0);bad=[]
   for _,q in a.iterrows():
    if q.prior_missed_meals!=miss[q.actor,q.day]:bad.append(q.meal_id)
   ck(n+' prior missed meal history exact',not bad,bad[:3])
   b=L[L.action=='bundle-reserve'];by=collections.defaultdict(list)
   for _,q in b.iterrows():by[q.destination.split(':',2)[2]].append((q.unit,int(q.quantity)))
   ck(n+' bundle only whole five food groups reserved',all(len(by[mid])==5 and len(set(u for u,q in by[mid]))==5 for mid in a.loc[a.allocated==True,'meal_id']) and not (set(by)-set(a.loc[a.allocated==True,'meal_id'])))
 ck('district nutrition adequacy intentionally null',all(N.nutrient_adequacy=='') and all(N.food_group_slots_ok<=15))
 pending('district real nutrient adequacy, temperatures, source availability and transport rights','raw recipe coverage and finite supplies only; no physical health or capacity')
