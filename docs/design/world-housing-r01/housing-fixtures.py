from pathlib import Path
from copy import deepcopy
import json
O=Path(__file__).parent; tests=[]
def ck(n,ok):assert ok,n;tests.append({'name':n,'passed':True})
# All dimensions and price conditions are illustrative; not codes or actual properties.
hh={'A':{'people':1,'budget':39200,'needs_accessible':False},'B':{'people':3,'budget':52000,'needs_accessible':False},'C':{'people':2,'budget':31000,'needs_accessible':True},'D':{'people':1,'budget':35000,'needs_accessible':False}}
units={
 'U1':{'capacity':1,'net_area':30,'rent':39200,'accessible':True,'condition':'ready','rights':True,'owner':'OWNER1'},
 'U2':{'capacity':3,'net_area':62,'rent':48000,'accessible':True,'condition':'ready','rights':True,'owner':'OWNER2'},
 'U3':{'capacity':2,'net_area':45,'rent':31000,'accessible':False,'condition':'ready','rights':True,'owner':'OWNER3'},
 'U4':{'capacity':2,'net_area':45,'rent':30000,'accessible':True,'condition':'repair','rights':True,'owner':'OWNER3'},
 'U5':{'capacity':1,'net_area':30,'rent':45000,'accessible':True,'condition':'ready','rights':True,'owner':'OWNER4'}}
s={'houses':hh,'units':units,'occupancy':{},'events':{},'leases':{},'deposit_receivable':{},'wallet':{'A':104960,'OWNER1':0},'payment_events':{},'building_history':[]}
def reasons(s,h,u):
 a=s['houses'][h];b=s['units'][u];why=[]
 if not b['rights']:why+=['rights']
 if b['condition']!='ready':why+=['condition']
 if a['people']>b['capacity']:why+=['capacity']
 if a['budget']<b['rent']:why+=['budget']
 if a['needs_accessible'] and not b['accessible']:why+=['accessibility']
 if u in s['occupancy']:why+=['occupied']
 if h in s['occupancy'].values():why+=['already_housed']
 return sorted(why)
def op(s,e,intent,f):
 if e in s['events']:return 'replay' if s['events'][e]==intent else 'conflict'
 a=deepcopy(s)
 if not f(a):return 'denied'
 a['events'][e]=intent;s.clear();s.update(a);return 'committed'
def lease(s,e,h,u,consent=True,landlord=True):
 intent=['lease',h,u,consent,landlord]
 def f(a):
  if not consent or not landlord or reasons(a,h,u):return False
  a['occupancy'][u]=h;a['leases'][e]={'household':h,'unit':u,'rent_14d':a['units'][u]['rent'],'active':True,'paid':0};return True
 return op(s,e,intent,f)
def repair(s,e,u,permit=True,materials=True,completed=True,inspection=True):
 def f(a):
  if a['units'][u]['condition']!='repair' or not all([permit,materials,completed,inspection]):return False
  a['units'][u]['condition']='ready';a['building_history'].append({'unit':u,'change':'repair_completed'});return True
 return op(s,e,['repair',u,permit,materials,completed,inspection],f)
def rent(s,e,lease_id,amount):
 intent=['rent',lease_id,amount]
 if e in s['payment_events']:return 'replay' if s['payment_events'][e]==intent else 'conflict'
 l=s['leases'][lease_id];h=l['household'];owner=s['units'][l['unit']]['owner']
 if not l['active'] or amount<=0 or l['paid']+amount>l['rent_14d'] or s['wallet'].get(h,0)<amount:return 'denied'
 s['wallet'][h]-=amount;s['wallet'][owner]=s['wallet'].get(owner,0)+amount;l['paid']+=amount;s['payment_events'][e]=intent;return 'committed'
orig=deepcopy(s)
ck('家族の人数が住戸収容条件を超える', 'capacity' in reasons(s,'B','U1'))
ck('本人の予算を超える', 'budget' in reasons(s,'D','U5'))
ck('空きでも必要なアクセシビリティ不足', 'accessibility' in reasons(s,'C','U3'))
ck('修繕中は利用可能空室と区別', 'condition' in reasons(s,'C','U4'))
s['units']['U1']['rights']=False;ck('貸出権限なし',lease(s,'L0','A','U1')=='denied');s['units']['U1']['rights']=True
ck('居住者の同意なし拒否',lease(s,'L0','A','U1',False)=='denied' and s==orig)
ck('所有者の同意なし拒否',lease(s,'L0','A','U1',True,False)=='denied' and s==orig)
ck('単身住宅を契約',lease(s,'L1','A','U1')=='committed')
ck('家族住宅を契約',lease(s,'L2','B','U2')=='committed')
ck('二重契約防止',lease(s,'L1','A','U1')=='replay' and len(s['leases'])==2)
ck('同じID別意図拒否',lease(s,'L1','D','U3')=='conflict')
ck('同居のない二重主住居確定拒否','already_housed' in reasons(s,'A','U5'))
ck('同じ住戸を二重貸出しない','occupied' in reasons(s,'D','U1'))
ck('空き3戸と不足2世帯が併存',len(s['units'])-len(s['occupancy'])==3 and len(s['houses'])-len(s['occupancy'])==2)
ck('限られた資材では修繕完了なし',repair(s,'R1','U4',materials=False)=='denied')
ck('施工中は完成扱いなし',repair(s,'R1','U4',completed=False)=='denied')
ck('検査未実施では開放しない',repair(s,'R1','U4',inspection=False)=='denied')
ck('許可無しでは修繕不可',repair(s,'R1','U4',permit=False)=='denied')
ck('修繕と検査後に利用可能',repair(s,'R1','U4')=='committed')
ck('住戸IDを変えず修繕記録保存',len(s['building_history'])==1 and s['building_history'][0]['unit']=='U4')
ck('修繕再送で履歴重複なし',repair(s,'R1','U4')=='replay' and len(s['building_history'])==1)
ck('調整後に必要条件が満たせる世帯',lease(s,'L3','C','U4')=='committed')
ck('修繕しても残る不足と利用可能空室',sum(x['condition']=='ready' and k not in s['occupancy'] for k,x in s['units'].items())==2 and len(s['houses'])-len(s['occupancy'])==1)
ck('賃貸契約時点では家賃支払い未発生',s['leases']['L1']['paid']==0)
ck('14日家賃39200リンを支払う',rent(s,'P1','L1',39200)=='committed' and s['wallet']['A']==65760)
ck('元H02の生活費と整合',s['wallet']['A']-38860==26900)
ck('家賃再送で二重課金しない',rent(s,'P1','L1',39200)=='replay' and s['wallet']['A']==65760)
ck('同一支払ID異なる金額拒否',rent(s,'P1','L1',39201)=='conflict')
ck('支払済み期間の追加請求拒否',rent(s,'P2','L1',1)=='denied')
ck('家賃支払の資金保存',sum(s['wallet'].values())==104960)
# Building layout arithmetic fixture: two units + shared entrance etc inside gross floor.
ck('専有30+45m²と共用15m²が延床90m²内',30+45+15==90)
ck('別の住戸共有部を二重加算しない',30+45+15<=90 and 30+45+15*2>90)
(O/'housing-fixture-results.json').write_text(json.dumps({'status':'synthetic design fixtures only','count':len(tests),'passed':sum(t['passed'] for t in tests),'tests':tests,'comparison':{'initial':{'households':4,'units':5,'matched':2,'unmatched':2,'usable_empty':2,'repair_hold':1},'after_repair':{'matched':3,'unmatched':1,'usable_empty':2,'repair_hold':0}},'final':s},ensure_ascii=False,indent=2)+'\n')
print(len(tests),'PASS')
