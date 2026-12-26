"""Illustrative settlement timing test, not actual Minashiro payday or lease rules."""
from pathlib import Path
import json
P=Path(__file__).resolve().parent
case=next(x for x in json.load(open(P/'household-review.json')) if x['id']=='H02')
b=case['baseline'];inc=b['net_income']; rent=b['categories']['住宅']; other=b['expenditure']-rent
base,extra=divmod(other,14)
def run(name,payday,rentday,opening,expected_solvent=None,extra_rent=0):
 events=[];bal=opening;minbal=opening
 for day in range(1,15):
  items=[('家賃',-rent-extra_rent)] if day==rentday else []
  items.append(('その他生活費',-(base+(day<=extra))))
  if day==payday:items.append(('給与',inc))
  for reason,amount in items:
   bal+=amount;minbal=min(minbal,bal);events.append(dict(day=day,reason=reason,amount=amount,projected_balance=bal))
 assert bal==opening+inc-b['expenditure']-extra_rent
 solvent=minbal>=0
 if expected_solvent is not None:assert solvent==expected_solvent
 return dict(name=name,payday=payday,rentday=rentday,opening_cash=opening,projected_end=bal,projected_minimum=minbal,minimum_opening_cash=max(0,opening-minbal),solvent=solvent,events=events)
r=[
 run('late_pay_rent_first_zero_cash',14,1,0,False),
 run('earlier_pay_late_rent_zero_cash',1,14,0,False),
 run('earlier_pay_late_rent_initial_buffer',1,14,3000,True),
 run('late_pay_rent_first_buffer',14,1,b['expenditure'],True),
 run('higher_rent_plus20_late_pay',14,1,b['expenditure'],False,extra_rent=rent//5)
]
assert r[0]['projected_end']==r[1]['projected_end']==b['remaining'] and r[0]['minimum_opening_cash']==b['expenditure']
assert r[1]['minimum_opening_cash']<r[0]['minimum_opening_cash']
(P/'cashflow-review.json').write_text(json.dumps(dict(status='counterfactual timing examples; no actual pay dates or game behavior',same_period_income=inc,normal_period_spend=b['expenditure'],timing_cases=r),ensure_ascii=False,indent=2)+'\n')
print([(x['name'],x['projected_end'],x['projected_minimum'],x['minimum_opening_cash'],x['solvent']) for x in r])
