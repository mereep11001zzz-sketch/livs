"""Fictional scheduling/ledger test; no clinical thresholds, diagnosis or treatment instructions."""
from pathlib import Path
from copy import deepcopy
import json
O=Path(__file__).parent;tests=[]
def ck(n,ok):assert ok,n;tests.append({'name':n,'passed':True})
s={'people':{'A':{'eligible':True,'consent':True,'access':True,'clinical_assessment':'pending','health_record':[]},'B':{'eligible':True,'consent':True,'access':True,'clinical_assessment':'pending','health_record':[]},'C':{'eligible':True,'consent':True,'access':False,'clinical_assessment':'pending','health_record':[]},'D':{'eligible':True,'consent':False,'access':True,'clinical_assessment':'pending','health_record':[]}},'facilities':{'C1':{'staff':2,'equipment':3,'power':True,'staff_authorized':True,'open':True,'reserved':[]},'H1':{'staff':1,'equipment':1,'power':True,'staff_authorized':True,'open':True,'reserved':[]}},'events':{},'bookings':{},'care_records':{},'referrals':{},'transport':{'route_candidate':'SEA-0020','available':False},'supply':{'stock':2,'transit':0,'received_events':{},'issued':0},'wallet':{'A':3000,'fund':7000,'provider':0},'payment_events':{}}
def op(s,e,intent,f):
 if e in s['events']:return 'replay' if s['events'][e]==intent else 'conflict'
 a=deepcopy(s)
 if not f(a):return 'denied'
 a['events'][e]=intent;s.clear();s.update(a);return 'committed'
def book(s,e,p,fac,authorized=True):
 def f(a):
  l=a['people'][p];o=a['facilities'][fac]
  if not l['eligible'] or not l['consent'] or not l['access'] or not authorized or not(o['open'] and o['power'] and o['staff_authorized']) or len(o['reserved'])>=min(o['staff'],o['equipment']):return False
  if any(a['bookings'][x]['person']==p and a['bookings'][x]['status']=='reserved' for x in a['bookings']):return False
  o['reserved'].append(e);a['bookings'][e]={'person':p,'facility':fac,'status':'reserved'};return True
 return op(s,e,['book',p,fac,authorized],f)
def deliver(s,e,b,professional_attested=True):
 def f(a):
  x=a['bookings'].get(b)
  if not x or x['status']!='reserved' or not professional_attested:return False
  p=a['facilities'][x['facility']]
  if not(p['power'] and p['open'] and p['staff_authorized']):return False
  v=a['people'][x['person']]
  if not(v['access'] and v['consent']):return False
  x['status']='delivered';p['reserved'].remove(b);a['care_records'][e]={'person':x['person'],'booking':b,'outcome':'documented_not_automatic_diagnosis'};v['health_record'].append(e);return True
 return op(s,e,['deliver',b,professional_attested],f)
def refer(s,e,p,provider_approved=True):
 def f(a):
  if not provider_approved or not a['people'][p]['consent'] or not a['people'][p]['health_record']:return False
  a['referrals'][e]={'person':p,'origin':'C1','destination':'H1','arrived':False};return True
 return op(s,e,['refer',p,provider_approved],f)
def arrive(s,e,r):
 def f(a):
  if r not in a['referrals'] or not a['transport']['available']:return False
  if a['referrals'][r]['arrived']:return False
  a['referrals'][r]['arrived']=True;return True
 return op(s,e,['arrival',r],f)
def payment(s,e,record,patient,pool):
 intent=[record,patient,pool]
 if e in s['payment_events']:return 'replay' if s['payment_events'][e]==intent else 'conflict'
 if record not in s['care_records'] or record=='unconfirmed' or patient<0 or pool<0 or patient+pool!=10000:return 'denied'
 if any(r[0]==record for r in s['payment_events'].values()):return 'denied'
 if s['wallet']['A']<patient or s['wallet']['fund']<pool:return 'denied'
 s['wallet']['A']-=patient;s['wallet']['fund']-=pool;s['wallet']['provider']+=patient+pool;s['payment_events'][e]=intent;return 'committed'
def dispatch(s,e,n):
 def f(a):
  if n<=0:return False
  a['supply']['transit']+=n;return True
 # External supplier stock not modeled; this fixture starts with separately confirmed external dispatch.
 return op(s,e,['dispatch',n],f)
def receive(s,e,n):
 def f(a):
  if n<=0 or n>a['supply']['transit']:return False
  a['supply']['transit']-=n;a['supply']['stock']+=n;return True
 return op(s,e,['receive',n],f)
def issue(s,e,p,n,provider_approved=True):
 def f(a):
  if n<=0 or n>a['supply']['stock'] or not provider_approved or p not in a['people'] or not a['people'][p]['consent']:return False
  a['supply']['stock']-=n;a['supply']['issued']+=n;return True
 return op(s,e,['issue',p,n,provider_approved],f)
ck('保障資格だけでは利用できない',book(s,'B0','C','C1')=='denied')
ck('同意条件を独立',book(s,'B0','D','C1')=='denied')
ck('提供権限なしを拒否',book(s,'B0','A','C1',False)=='denied')
s['facilities']['C1']['staff_authorized']=False;ck('資格未確認で予約拒否',book(s,'B0','A','C1')=='denied');s['facilities']['C1']['staff_authorized']=True
ck('予約成立',book(s,'B1','A','C1')=='committed')
ck('予約の再送で二重枠なし',book(s,'B1','A','C1')=='replay' and len(s['facilities']['C1']['reserved'])==1)
ck('同じID別内容拒否',book(s,'B1','B','C1')=='conflict')
ck('二人目予約',book(s,'B2','B','C1')=='committed')
s['people']['C']['access']=True
ck('設備3でも担当者2なら予約できない',book(s,'B3','C','C1')=='denied')
ck('予約だけで健康記録を変えない',s['people']['A']['health_record']==[])
ck('記録なし請求不可',payment(s,'P0','unconfirmed',3000,7000)=='denied')
s['facilities']['C1']['power']=False;ck('停電時に確認済予約でも提供扱い不可',deliver(s,'V1','B1')=='denied');s['facilities']['C1']['power']=True
ck('実施確認で履歴が生まれる',deliver(s,'V1','B1')=='committed' and s['people']['A']['health_record']==['V1'])
ck('実施再送で履歴二重化なし',deliver(s,'V1','B1')=='replay' and len(s['people']['A']['health_record'])==1)
ck('専門家による評価とは区別',s['people']['A']['clinical_assessment']=='pending')
ck('担当者確認なし実施扱い不可',deliver(s,'V2','B2',False)=='denied')
ck('紹介許可なし拒否',refer(s,'R1','A',False)=='denied')
ck('紹介成立と実到着分離',refer(s,'R1','A')=='committed' and not s['referrals']['R1']['arrived'])
ck('交通候補があっても運休なら到着不可',arrive(s,'T1','R1')=='denied')
s['transport']['available']=True;ck('交通復旧後の実到着記録',arrive(s,'T1','R1')=='committed')
ck('到着と専門対応は別',not any(x['facility']=='H1' for x in s['bookings'].values()))
ck('支払は本人・基金を区別',payment(s,'P1','V1',3000,7000)=='committed' and s['wallet']['provider']==10000)
ck('再送で二重請求なし',payment(s,'P1','V1',3000,7000)=='replay')
ck('変更された同ID請求拒否',payment(s,'P1','V1',2999,7001)=='conflict')
ck('会計総額保存',sum(s['wallet'].values())==10000)
ck('供給品の承認なし交付不可',issue(s,'I1','A',1,False)=='denied')
ck('未入荷数量を交付不可',issue(s,'I1','A',3)=='denied')
ck('発送と到着別管理',dispatch(s,'S1',3)=='committed' and s['supply']['stock']==2 and s['supply']['transit']==3)
ck('輸送中の重複発送拒否',dispatch(s,'S1',3)=='replay' and s['supply']['transit']==3)
ck('実受領後の在庫更新',receive(s,'R2',3)=='committed' and s['supply']['stock']==5)
ck('権限付き交付と在庫保存',issue(s,'I1','A',1)=='committed' and s['supply']['stock']+s['supply']['issued']+s['supply']['transit']==5)
ck('交付の再送で二重消費なし',issue(s,'I1','A',1)=='replay' and s['supply']['issued']==1)
(O/'health-fixture-results.json').write_text(json.dumps({'status':'fictional ledger/booking checks only, no clinical guidance','count':len(tests),'passed':sum(t['passed'] for t in tests),'tests':tests,'final_state':s},ensure_ascii=False,indent=2)+'\n')
print(len(tests),'PASS')
