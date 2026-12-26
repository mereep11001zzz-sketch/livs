"""Synthetic design checks, not the LIVS runtime or legal rates."""
import json
from pathlib import Path
D=Path(__file__).resolve().parent
H={r['id']:r['baseline'] for r in json.loads((D.parent/'world-living-costs-r01/household-review.json').read_text())}
results=[]
def check(name,condition,**evidence):
 assert condition,name
 results.append(dict(name=name,passed=True,**evidence))
# H02: keep original 18% payroll deduction, only split in this candidate.
gross=H['H02']['gross']; deduction=H['H02']['withholding']
alloc={'general_tax':gross*8//100,'health_pool':gross*4//100,'pension_pool':gross*5//100,'unemployment_pool':gross*1//100}
assert all(v>=0 for v in alloc.values())
check('employee deduction split preserves baseline',sum(alloc.values())==deduction and gross-deduction==H['H02']['net_income'],gross=gross,alloc=alloc,net=gross-deduction,remaining=H['H02']['remaining'])
# Health case: one service, 10000 MNR tariff, co-pay 3000 existing candidate.
# A payment is due only after completed, evidenced service: absent slot/staff/fund => reason, not ghost care.
accounts={'patient':12000,'health_pool':20000,'clinic':0}
paid=set()
def deliver(tx,eligible,staff,slots,supply,consented=True):
 if tx in paid:return 'duplicate'
 if not eligible:return 'eligibility'
 if not consented:return 'consent'
 if not staff:return 'qualified_staff'
 if not slots:return 'wait_for_slot'
 if not supply:return 'supply'
 if accounts['patient']<3000 or accounts['health_pool']<7000:return 'funding'
 accounts['patient']-=3000;accounts['health_pool']-=7000;accounts['clinic']+=10000;paid.add(tx)
 return 'delivered'
initial=sum(accounts.values()); frozen=accounts.copy()
for tx,kwargs,expected in [
 ('a',(False,True,1,True),'eligibility'),('b',(True,False,1,True),'qualified_staff'),
 ('c',(True,True,0,True),'wait_for_slot'),('d',(True,True,1,False),'supply'),
 ('e',(True,True,1,True,False),'consent')]:
 check('health '+expected,deliver(tx,*kwargs)==expected and accounts==frozen)
check('health delivered split',deliver('f',True,True,1,True)=='delivered' and accounts=={'patient':9000,'health_pool':13000,'clinic':10000})
check('health duplicate rejected',deliver('f',True,True,1,True)=='duplicate' and sum(accounts.values())==initial)
check('health insufficient pool', deliver('g',True,True,1,True)=='delivered' and deliver('h',True,True,1,True)=='funding' and sum(accounts.values())==initial)
# H05 unemployed: same need, candidate entitlement only after eligibility calculation.
def entitlement(contributions,registered,period,asset_check=True):
 if not registered:return 0,'registration pending'
 if period>2:return 0,'duration ended'
 if contributions>=6:return 36000,'insured fixture'
 if asset_check:return 15000,'means-tested fixture'
 return 0,'criteria not met'
for label,args,expected in [
 ('insured',(6,True,1),36000),('means-tested',(2,True,1),15000),
 ('not yet registered',(6,False,1),0),('duration ended',(6,True,3),0),
 ('asset test fails',(2,True,1,False),0)]:
 award,why=entitlement(*args)
 check('unemployment '+label,award==expected,award=award,why=why,household_period_balance=H['H05']['remaining']+award)
# Restricted public fund, no invented cash. Accrued obligations kept separately.
fund={'opening':50000,'collected_contributions':25000,'authorized_transfer':10000,'administrative_cost_paid':5000}
available=fund['opening']+fund['collected_contributions']+fund['authorized_transfer']-fund['administrative_cost_paid']
claims=[{'id':'A','owed':36000,'due_day':7},{'id':'B','owed':36000,'due_day':14},{'id':'C','owed':15000,'due_day':14}]
liability=sum(c['owed'] for c in claims)
for c in sorted(claims,key=lambda x:(x['due_day'],x['id'])):
 c['paid']=c['owed'] if available>=c['owed'] else 0
 available-=c['paid'];c['unpaid']=c['owed']-c['paid']
check('restricted fund reconciles',available==8000 and sum(c['unpaid'] for c in claims)==15000 and available+sum(c['paid'] for c in claims)==80000 and liability==87000,**fund,claims=claims,closing_cash=available,unpaid_liability=15000)
# School eligibility and seat capacity separate; no enrollment is fabricated.
def school(eligible,qualified_teachers,free_seats,accessible):
 if not eligible:return 'eligibility review'
 if not qualified_teachers:return 'staff shortage'
 if not free_seats:return 'waiting list'
 if not accessible:return 'access arrangement needed'
 return 'place accepted'
for args,expected in [((True,2,1,True),'place accepted'),((True,2,0,True),'waiting list'),((True,0,1,True),'staff shortage'),((True,2,1,False),'access arrangement needed'),((False,2,1,True),'eligibility review')]:
 check('school '+expected,school(*args)==expected)
# Actual clinic capacity is min of each limiting resource in a matched 14-day window.
regions=[]
for label,slots,staff,supply,funded,reachable in [('千凪・仮比較',20,16,18,15,20),('北凪・仮比較',20,8,12,15,14)]:
 demand=20; cap=min(demand,slots,staff,supply,funded,reachable)
 regions.append(dict(label=label,eligible_requests=demand,facility_slots=slots,staff_slots=staff,supply_slots=supply,funded_slots=funded,reachable_slots=reachable,service_possible=cap,unmet=demand-cap))
check('same policy different capacity',regions[0]['service_possible']==15 and regions[1]['service_possible']==8,regions=regions)
# Bank and tax rates are not enacted; age values not tied to compressed calendar.
out={'status':'synthetic design fixtures only','passed':len(results),'failed':0,'results':results,'matched_region_comparison':regions,'unemployment_baseline':H['H05']['remaining'],'policy_versions_consumed':['W81-R01'],'actual_service_delivery_verified':False}
(D/'service-fixture-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('PASS',len(results),'synthetic cases')
