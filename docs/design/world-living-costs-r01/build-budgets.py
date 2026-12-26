from pathlib import Path
import json,csv
from fractions import Fraction
from collections import defaultdict
P=Path(__file__).resolve().parent;D=P.parent
read=lambda n:json.loads((P/n).read_text())
prices=read('prices.json');jobs=read('wage-candidates.json');cases=read('household-inputs.json');breakdowns=read('cost-breakdowns.json')
p={a['id']:a for a in prices};j={a['id']:a for a in jobs}
calendar=json.loads((D/'world-calendar-r01/calendar-review.json').read_text())
assert calendar['days_per_month']==14 and calendar['days_per_week']==7 and calendar['days_per_year']==56
currency=json.loads((D/'world-currencies-r01/currency-registry.json').read_text());mnr=next(x for x in currency['currencies'] if x['currency_id']=='CUR-N08')
assert mnr['code']=='MNR' and mnr['minor_unit_exponent']==0
assert len(p)==36 and len(j)==7 and all(x['price_MNR']>0 and isinstance(x['price_MNR'],int) for x in prices)
assert p['MNR-P001']['price_MNR']==150 and p['MNR-P002']['price_MNR']==800
for b in breakdowns:
 assert sum(b[k] for k in ('materials','packaging','labor','distribution','overheads','margin'))==b['total']==p[b['item_id']]['price_MNR']
def rounded(n):
 n=Fraction(n);return (2*n.numerator+n.denominator)//(2*n.denominator)
def calculate(case,rent_factor=Fraction(1),food_factor=Fraction(1),lost_hours=0):
 workers=[]
 for idx,w in enumerate(case['workers']):
  hrs=max(0,Fraction(str(w['hours_per_shift']))*w['days']-(lost_hours if idx==0 else 0))
  assert w['days']<=14 and hrs<=112
  gross=rounded(j[w['job_id']]['hourly_MNR']*hrs);withheld=rounded(Fraction(gross*w['deduction_bp'],10000))
  workers.append(dict(**w,hours=float(hrs),gross=gross,withholding=withheld,net=gross-withheld))
 income=sum(x['net'] for x in workers)+sum(x['amount'] for x in case['transfers'])
 categories=defaultdict(int);lines=[]
 for a in case['purchases']:
  item=p[a['item_id']];f=rent_factor if item['category']=='住宅' and item['billing']=='賃料日割' else (food_factor if item['category'] in ('食事','食品','飲料') else 1)
  unit=rounded(item['price_MNR']*f);subtotal=unit*a['quantity']
  categories[item['category']]+=subtotal;lines.append(dict(item_id=item['id'],item=item['name'],quantity=a['quantity'],unit_price=unit,subtotal=subtotal))
 exp=sum(categories.values());meal=sum(x['quantity'] for x in case['purchases'] if p[x['item_id']]['category']=='食事')
 assert meal==case['members']*3*14 and sum(x['subtotal'] for x in lines)==exp
 return dict(gross=sum(x['gross'] for x in workers),withholding=sum(x['withholding'] for x in workers),transfers=sum(x['amount'] for x in case['transfers']),net_income=income,expenditure=exp,remaining=income-exp,meal_count=meal,work_hours=sum(x['hours'] for x in workers),categories=dict(categories),workers=workers,purchases=lines)
l=[]
for case in cases:
 baseline=calculate(case)
 stress={'rent_plus_20pct':calculate(case,rent_factor=Fraction(6,5)),'food_plus_20pct':calculate(case,food_factor=Fraction(6,5)),'lost_16_work_hours':calculate(case,lost_hours=16),'combined':calculate(case,rent_factor=Fraction(6,5),food_factor=Fraction(6,5),lost_hours=16)}
 l.append(dict(id=case['id'],label=case['label'],members=case['members'],notes=case['notes'],baseline=baseline,stress=stress,opening_balance_not_assigned=True))
for r in l:
 print(r['id'],r['label'],r['baseline']['gross'],r['baseline']['net_income'],r['baseline']['expenditure'],r['baseline']['remaining'],[x['remaining'] for x in r['stress'].values()])
 assert r['stress']['combined']['remaining']<=r['baseline']['remaining']
 assert r['baseline']['remaining']==r['baseline']['net_income']-r['baseline']['expenditure']
assert l[0]['baseline']['remaining']>0 and l[0]['stress']['combined']['remaining']<0
assert l[-1]['baseline']['remaining']<0 
v=dict(status='fictional design candidates; arithmetic validation only',currency='MNR',currency_minor_unit_exponent=0,period_world_days=14,price_items=len(prices),wage_cases=len(jobs),cost_breakdowns=len(breakdowns),household_cases=len(l),stress_cases=len(l)*4,all_meals_accounted=True,real_japan_prices_or_fx_imported=False,actual_tax_rate_adopted=False,actual_price_or_wage_adopted=False,game_implementation_verified=False,source='WORLD75 e2e6325, WORLD68 calendar')
(P/'household-review.json').write_text(json.dumps(l,ensure_ascii=False,indent=2)+'\n')
(P/'validation.json').write_text(json.dumps(v,indent=2)+'\n')
with (P/'period-budget-summary.tsv').open('w') as file:
 w=csv.writer(file,delimiter='\t');w.writerow(['id','label','net_income_MNR','expenditure_MNR','remaining_MNR','rent_20pct_remaining','food_20pct_remaining','lost16h_remaining','combined_remaining'])
 for r in l:
  b=r['baseline'];w.writerow([r['id'],r['label'],b['net_income'],b['expenditure'],b['remaining']]+[x['remaining'] for x in r['stress'].values()])
