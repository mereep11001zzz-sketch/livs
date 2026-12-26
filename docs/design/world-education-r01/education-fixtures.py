"""Synthetic schooling and learning contracts, not actual education rules."""
from pathlib import Path
from copy import deepcopy
import json
O=Path(__file__).parent;tests=[]
def ck(n,ok):assert ok,n;tests.append({'name':n,'passed':True})
# Illustrative 6 learners, two sessions and an overlapping private lesson.
students={
 'A':{'eligible':True,'access':True,'consent':True,'available':(0,6),'credits':0,'skills':0,'registered':False},
 'B':{'eligible':True,'access':True,'consent':True,'available':(0,6),'credits':0,'skills':0,'registered':False},
 'C':{'eligible':True,'access':False,'consent':True,'available':(0,6),'credits':0,'skills':0,'registered':False},
 'D':{'eligible':True,'access':True,'consent':False,'available':(0,6),'credits':0,'skills':0,'registered':False},
 'E':{'eligible':False,'access':True,'consent':True,'available':(0,6),'credits':0,'skills':0,'registered':False},
 'F':{'eligible':True,'access':True,'consent':True,'available':(3,6),'credits':0,'skills':0,'registered':False}}
s={'students':students,'sessions':{'J1':{'room':'R1','teacher':'T1','start':0,'end':3,'room_capacity':4,'staff_capacity':2,'equipment_capacity':4,'funded':True,'teacher_qualified':True,'remote_available':False,'status':'planned'},'J2':{'room':'R2','teacher':'T2','start':3,'end':6,'room_capacity':4,'staff_capacity':3,'equipment_capacity':3,'funded':True,'teacher_qualified':True,'remote_available':False,'status':'planned'},'X':{'room':'R1','teacher':'T1','start':2,'end':5,'room_capacity':1,'staff_capacity':1,'equipment_capacity':1,'funded':True,'teacher_qualified':True,'remote_available':False,'status':'planned'}},'enrollment':{},'events':{},'attendance':{},'assessments':{},'certificates':{},'payments':{},'wallet':{'fund':12000,'school':0}}
def op(s,e,intent,f):
 if e in s['events']:return 'replay' if s['events'][e]==intent else 'conflict'
 a=deepcopy(s)
 if not f(a):return 'denied'
 a['events'][e]=intent;s.clear();s.update(a);return 'committed'
def open_session(s,e,x):
 def f(a):
  p=a['sessions'][x]
  if p['status']!='planned' or not p['funded'] or not p['teacher_qualified'] or min(p['staff_capacity'],p['room_capacity'],p['equipment_capacity'])<=0:return False
  for k,q in a['sessions'].items():
   if k!=x and q['status']=='open' and (q['teacher']==p['teacher'] or q['room']==p['room']) and p['start']<q['end'] and q['start']<p['end']:return False
  p['status']='open';return True
 return op(s,e,['open',x],f)
def enroll(s,e,person,x):
 def f(a):
  u=a['students'][person];p=a['sessions'][x]
  if p['status']!='open' or not u['eligible'] or not u['consent'] or not (u['access'] or p['remote_available']) or not(u['available'][0]<=p['start']<p['end']<=u['available'][1]):return False
  e0=a['enrollment'].setdefault(x,[])
  if person in e0 or len(e0)>=min(p['staff_capacity'],p['room_capacity'],p['equipment_capacity']):return False
  for k,roster in a['enrollment'].items():
   q=a['sessions'][k]
   if person in roster and p['start']<q['end'] and q['start']<p['end']:return False
  e0.append(person);u['registered']=True;return True
 return op(s,e,['enroll',person,x],f)
def attend(s,e,person,x,h,practice):
 def f(a):
  p=a['sessions'][x]
  if person not in a['enrollment'].get(x,[]) or h<=0 or h>p['end']-p['start'] or practice<0 or practice>h:return False
  k=person+'-'+x
  if k in a['attendance']:return False
  a['attendance'][k]={'hours':h,'practice':practice};a['students'][person]['skills']+=practice
  return True
 return op(s,e,['attend',person,x,h,practice],f)
def assess(s,e,person,x,demonstrated,assessor):
 def f(a):
  k=person+'-'+x
  if k not in a['attendance'] or not assessor or not demonstrated or a['attendance'][k]['practice']<2 or k in a['assessments']:return False
  a['assessments'][k]='passed';a['students'][person]['credits']+=1;return True
 return op(s,e,['assess',person,x,demonstrated,assessor],f)
def cert(s,e,person,x,authority):
 def f(a):
  k=person+'-'+x
  if a['assessments'].get(k)!='passed' or not authority or k in a['certificates']:return False
  a['certificates'][k]={'holder':person,'course':x,'issuer':'FIX-SCHOOL','version':1};return True
 return op(s,e,['cert',person,x,authority],f)
def pay(s,e,x,q):
 intent=[x,q]
 if e in s['payments']:return 'replay' if s['payments'][e]==intent else 'conflict'
 if s['sessions'][x]['status']!='open' or not any(k.endswith('-'+x) for k in s['attendance']) or q<=0 or s['wallet']['fund']<q:return 'denied'
 s['wallet']['fund']-=q;s['wallet']['school']+=q;s['payments'][e]=intent;return 'committed'
# Test eligibility, infrastructure, booking, instructional learning and source of payment.
s['sessions']['J1']['funded']=False;ck('財源なしで開講を成立させない',open_session(s,'O1','J1')=='denied');s['sessions']['J1']['funded']=True
s['sessions']['J1']['teacher_qualified']=False;ck('担当資格なしで開講不可',open_session(s,'O1','J1')=='denied');s['sessions']['J1']['teacher_qualified']=True
ck('開講が成立',open_session(s,'O1','J1')=='committed')
ck('同一イベント再送で二重開講なし',open_session(s,'O1','J1')=='replay')
ck('教室・担当者の重複使用不可',open_session(s,'X0','X')=='denied')
ck('入学権利だけでは通学できない',enroll(s,'E0','C','J1')=='denied')
ck('本人・関係者の同意条件なし拒否',enroll(s,'E0','D','J1')=='denied')
ck('制度上の履修条件なし拒否',enroll(s,'E0','E','J1')=='denied')
ck('勤務・生活予定と重複拒否',enroll(s,'E0','F','J1')=='denied')
ck('学習者A入学',enroll(s,'E1','A','J1')=='committed')
ck('学習者B入学',enroll(s,'E2','B','J1')=='committed')
s['sessions']['J1']['remote_available']=True
ck('教室が4でも担当容量2なら受入不可',enroll(s,'E3','C','J1')=='denied')
ck('教室増設だけで不足は直らない',s['sessions']['J1']['room_capacity']==4 and len(s['enrollment']['J1'])==2)
ck('入学再送で二重予約なし',enroll(s,'E1','A','J1')=='replay')
ck('入学の意図変更拒否',enroll(s,'E1','A','J2')=='conflict')
ck('入学のみで単位や技能は増えない',s['students']['A']['credits']==0 and s['students']['A']['skills']==0)
ck('受講前の認定不可',cert(s,'C0','A','J1',True)=='denied')
ck('実授業参加前に提供対価確定しない',pay(s,'P0','J1',1000)=='denied')
ck('実習で技能履歴を増やす',attend(s,'A1','A','J1',3,2)=='committed' and s['students']['A']['skills']==2)
ck('出席再送で学習を増やさない',attend(s,'A1','A','J1',3,2)=='replay' and s['students']['A']['skills']==2)
ck('出席のみで単位付与されない',s['students']['A']['credits']==0)
ck('実演不足で評価不合格',assess(s,'S1','A','J1',False,True)=='denied')
ck('権限のない評価者は拒否',assess(s,'S1','A','J1',True,False)=='denied')
ck('実演と評価で単位確定',assess(s,'S1','A','J1',True,True)=='committed' and s['students']['A']['credits']==1)
ck('発行権限なし証明不可',cert(s,'C1','A','J1',False)=='denied')
ck('実技能と評価に基づく証明書',cert(s,'C1','A','J1',True)=='committed')
ck('同一証明書再送で重複なし',cert(s,'C1','A','J1',True)=='replay' and len(s['certificates'])==1)
ck('既存技能・証明を別の講座へ引継ぐ',open_session(s,'O2','J2')=='committed' and enroll(s,'E4','A','J2')=='committed' and s['students']['A']['skills']==2)
ck('互換・支援確認後に別時間の学習',enroll(s,'E5','F','J2')=='committed')
ck('提供確定後の仮授業料支払',pay(s,'P1','J1',1000)=='committed' and s['wallet']['school']==1000)
ck('再送で二重支払いなし',pay(s,'P1','J1',1000)=='replay' and s['wallet']['school']==1000)
ck('会計総額保存',sum(s['wallet'].values())==12000)
(O/'education-fixture-results.json').write_text(json.dumps({'status':'synthetic education design tests, no live school','count':len(tests),'passed':sum(t['passed'] for t in tests),'tests':tests,'final_state':s},ensure_ascii=False,indent=2)+'\n')
print(len(tests),'PASS')
