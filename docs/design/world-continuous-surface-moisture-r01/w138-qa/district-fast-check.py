D=ROOT/'w138-district'
if (D/'results.json').exists():
 import pandas as pd
 z=read(D/'results.json');m=pd.read_csv(D/'individual-meals.csv.gz',keep_default_na=False);p=pd.read_csv(D/'meal-plans.csv.gz',keep_default_na=False);l=pd.read_csv(D/'ledger.csv.gz',keep_default_na=False);v=pd.read_csv(D/'vehicles.csv.gz',keep_default_na=False);c=pd.read_csv(D/'clinical-cases.csv',keep_default_na=False)
 keys=['scenario','meal_id','actor','day','slot','place','kitchen'];ck('district fixed all planned identity rows',len(m)==len(p) and not m.duplicated(['scenario','meal_id']).any() and set(map(tuple,m[keys].values))==set(map(tuple,p[keys].values)),len(m))
 ck('district global time exact',((l.day*1440+l.minute)*60000000==l.world_us).all(),len(l))
 for a in z['summary']:
  n=a['scenario'];q=m[m.scenario==n];s=q[q.status=='fulfilled'];cc=c[c.scenario==n];ll=l[(l.scenario==n)&(l.status=='ok')];vv=v[v.scenario==n]
  ck(n+' group servings count and recipe',len(q)==a['individual_total'] and len(s)==a['individual_ok'] and (s.grain==s.grain_g).all() and (s.protein_g.isin([20,50])).all() and (s.vegetable_g==80).all() and (s.fruit_g==50).all() and (s.oil==s.oil_g).all() and (s.water_l==1).all() and (s.energy_wh==15).all())
  ck(n+' recipient served per actor',all(sum(s.actor==k)==x['ok'] and sum((q.actor==k)&(q.status=='blocked'))==x['blocked'] for k,x in a['per_person'].items()))
  ck(n+' clinic original and eventual totals',len(cc)==a['days'] and sum(cc.initial=='blocked')==a['clinic_original_failed'] and sum(cc.eventual=='rebooked_fulfilled')==a['clinic_recovered'])
  ck(n+' vehicle IDs and per trip capacities',not vv.vehicle_id.duplicated().any() and (vv.quantity<=vv.capacity).all())
  ck(n+' grocery truck mass reconciles',sum(vv.loc[vv.kind=='grocery','quantity'])==sum(ll.loc[ll.action=='grocery-delivery','quantity']))
  ck(n+' summary finite conservation arithmetic',all(x==a['end'][k]+a['consumed'].get(k,0) for k,x in a['initial'].items()))
 pending('district full chronological and regional-source replay','fixed food and clinical outputs available; only direct independent fast ledger checks at freeze')
