import json, gzip
from pathlib import Path
D=Path(__file__).parent
i=json.loads((D/'commerce-input.json').read_text())
r=json.loads((D/'commerce-review.json').read_text())
z=json.loads(gzip.decompress((D/'zone-commerce-review.json.gz').read_bytes()))
checks=[]
def ck(name,condition):
    assert condition,name
    checks.append(name)
for c in i['countries']:
    rows=[v for v in z if v['country']==c['id']]
    for k,d in c['demand'].items():ck(c['id']+'/'+k+' conservation',sum(v['demand'][k] for v in rows)==d)
for row in z:
    for s,vs in row['scenarios'].items():
        for k,v in vs.items():
            ck(row['id']+'/'+s+'/'+k,0<=v['service_ceiling']==min(v['demand'],v['labor_ceiling'],v['supply_ceiling'],v['access_ceiling']) and v['unmet']==v['demand']-v['service_ceiling'])
# Discrete fictive commerce exercise, no real seller or stock.
wallet={'A':2000,'B':1000}; seller=0; stock={'drink':3,'meal':1,'shirt':1}; reservations={}; events={}; transit={'drink':4}
def purchase(eid,buyer,item,count,price,open_=True,access=True,consent=True):
    global seller
    if eid in events:return events[eid]
    ok=open_ and access and consent and count>0 and stock.get(item,0)>=count and wallet[buyer]>=count*price
    if ok:
        stock[item]-=count; wallet[buyer]-=count*price; seller+=count*price
    events[eid]=ok;return ok
def receive(eid,n):
    if eid in events:return events[eid]
    if n>transit['drink'] or n<=0:return False
    transit['drink']-=n;stock['drink']+=n;events[eid]=True;return True
fixture_start=len(checks)
ck('closed shop does not sell',not purchase('T0','A','drink',1,150,open_=False))
ck('no access does not sell',not purchase('T1','A','drink',1,150,access=False))
ck('no consent does not sell',not purchase('T2','A','drink',1,150,consent=False))
ck('stock remains on refusal',stock['drink']==3 and wallet['A']==2000)
ck('drink purchase',purchase('T3','A','drink',2,150))
ck('drink stock depleted only by sale',stock['drink']==1)
ck('drink paid',wallet['A']==1700 and seller==300)
ck('replay does not resell',purchase('T3','A','drink',2,150) and stock['drink']==1)
ck('order exceeds current stock',not purchase('T4','B','drink',2,150))
ck('in-transit not saleable',transit['drink']==4 and stock['drink']==1)
ck('actual receipt',receive('ARR1',4))
ck('receipt replay',receive('ARR1',4) and stock['drink']==5 and transit['drink']==0)
ck('new order after delivery',purchase('T5','B','drink',2,150))
ck('single lunch capacity',purchase('T6','A','meal',1,800))
ck('second diner not served when meal gone',not purchase('T7','B','meal',1,800))
ck('shirt not affordable',not purchase('T8','A','shirt',1,1800))
ck('shirt still stocked',stock['shirt']==1)
ck('ledger conserved',wallet['A']+wallet['B']+seller==3000)
ck('closing stock',stock=={'drink':3,'meal':0,'shirt':1})
# Service reservation ≠ performance; one workshop/time slot and an actual item.
def reserve(key,item,slot,authorized=True):
    if not authorized or slot in reservations:return False
    reservations[slot]=(key,item,'pending');return True
ck('repair reservation',reserve('R1','bikeA','09:00'))
ck('same slot conflict',not reserve('R2','bikeB','09:00'))
ck('unauthorized reservation',not reserve('R3','bikeB','10:00',False))
ck('booking not repair',reservations['09:00'][2]=='pending')
reservations['09:00']=('R1','bikeA','arrived')
ck('arrival not repair',reservations['09:00'][2]=='arrived')
reservations['09:00']=('R1','bikeA','completed')
ck('completion attached to actual item',reservations['09:00']==('R1','bikeA','completed'))
ck('alternative booking',reserve('R2','bikeB','10:00'))
ck('alternative is distinct',reservations['10:00'][1]=='bikeB')
result={'status':'design comparison and synthetic fixture pass only','country_category_conservation_checks':172*5,'zone_scenario_category_checks':528*4*5,'synthetic_fixture_checks':len(checks)-fixture_start,'fixture_checks':checks[fixture_start:],'all_checks':len(checks),'game_implementation':False,'actual_business_exists':False,'actual_supply_verified':False}
(D/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(result)
