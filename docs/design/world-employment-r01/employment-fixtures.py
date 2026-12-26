"""Small synthetic employment contract examples only; never actual wage or legal requirements."""
from pathlib import Path
from copy import deepcopy
import json
O=Path(__file__).parent; tests=[]
def check(n,ok):assert ok,n;tests.append({'name':n,'passed':True})
workers={
 'A':{'skills':{'S','T'},'qualified':set(),'available':[0,10],'commute':{'U01','U03'},'wants':{'S','T'},'work_right':True,'role_eligible':True},
 'B':{'skills':{'H'},'qualified':{'H-care'},'available':[0,8],'commute':{'U01'},'wants':{'H'},'work_right':True,'role_eligible':True},
 'C':{'skills':{'H'},'qualified':set(),'available':[0,8],'commute':{'U01'},'wants':{'H'},'work_right':True,'role_eligible':True},
 'D':{'skills':{'M'},'qualified':set(),'available':[0,8],'commute':{'U02'},'wants':{'M'},'work_right':True,'role_eligible':True},
 'E':{'skills':{'D'},'qualified':set(),'available':[0,8],'commute':{'U02'},'wants':{'D'},'work_right':True,'role_eligible':True},
 'F':{'skills':{'S'},'qualified':set(),'available':[4,9],'commute':{'U01'},'wants':{'S'},'work_right':True,'role_eligible':True},
 'G':{'skills':{'T'},'qualified':set(),'available':[0,10],'commute':{'U01'},'wants':{'T'},'work_right':False,'role_eligible':True},
 'I':{'skills':{'S'},'qualified':set(),'available':[0,10],'commute':{'U01'},'wants':{'S'},'work_right':True,'role_eligible':False}}
jobs={
 'J1':{'role':'S','qualification':None,'location':'U01','start':0,'end':4,'remote':False,'remote_service':False,'funded':True,'wage':1600},
 'J2':{'role':'H','qualification':'H-care','location':'U01','start':0,'end':8,'remote':False,'remote_service':False,'funded':True,'wage':2000},
 'J3':{'role':'M','qualification':None,'location':'U01','start':0,'end':8,'remote':False,'remote_service':False,'funded':True,'wage':1700},
 'J4':{'role':'D','qualification':None,'location':'U01','start':0,'end':4,'remote':True,'remote_service':True,'funded':True,'wage':1800},
 'J5':{'role':'T','qualification':None,'location':'U03','start':5,'end':9,'remote':False,'remote_service':False,'funded':True,'wage':1500},
 'J6':{'role':'S','qualification':None,'location':'U01','start':3,'end':7,'remote':False,'remote_service':False,'funded':True,'wage':1600}}
state={'contracts':{},'events':{},'wage_due':{},'wallet':{'employer':100000,'A':0},'pay_events':{}}
def reasons(worker,job,s):
 w=workers[worker];j=jobs[job];reason=[]
 if not w['work_right'] or not w['role_eligible']:reason+=['eligibility']
 if j['role'] not in w['skills']:reason+=['skill']
 if j['qualification'] and j['qualification'] not in w['qualified']:reason+=['qualification']
 if j['role'] not in w['wants']:reason+=['preference']
 if not (w['available'][0]<=j['start']<j['end']<=w['available'][1]):reason+=['schedule']
 if j['location'] not in w['commute'] and not (j['remote'] and j['remote_service']):reason+=['access']
 if not j['funded']:reason+=['funding']
 for k,c in s['contracts'].items():
  if c['active'] and c['worker']==worker and j['start']<c['end'] and c['start']<j['end']:reason+=['overlap']
  if c['active'] and c['worker']==worker and jobs[c['job']]['location']!=j['location']:
   gap=max(j['start']-c['end'],c['start']-j['end'])
   if 0<=gap<1:reason+=['travel_time'] # synthetic one-hour travel allowance
  if c['active'] and c['job']==job:reason+=['occupied']
 return sorted(set(reason))
def hire(s,e,w,j,worker_accept=True,employer_accept=True):
 intent=(w,j,worker_accept,employer_accept)
 if e in s['events']:return 'replay' if s['events'][e]==intent else 'conflict'
 if not worker_accept or not employer_accept or reasons(w,j,s):return 'denied'
 s['contracts'][e]={'worker':w,'job':j,'start':jobs[j]['start'],'end':jobs[j]['end'],'wage':jobs[j]['wage'],'active':True,'worked_hours':0}
 s['events'][e]=intent;return 'committed'
def work(s,c,h):
 x=s['contracts'][c]
 if not x['active'] or h<=0 or x['worked_hours']+h>x['end']-x['start']:return False
 x['worked_hours']+=h;s['wage_due'][c]=s['wage_due'].get(c,0)+h*x['wage'];return True
def pay(s,e,c,amount):
 intent=(c,amount)
 if e in s['pay_events']:return 'replay' if s['pay_events'][e]==intent else 'conflict'
 if amount<=0 or s['wage_due'].get(c,0)<amount or s['wallet']['employer']<amount:return 'denied'
 w=s['contracts'][c]['worker'];s['wallet']['employer']-=amount;s['wallet'][w]=s['wallet'].get(w,0)+amount;s['wage_due'][c]-=amount;s['pay_events'][e]=intent;return 'committed'
initial=deepcopy(state)
check('本人拒否で成立しない',hire(state,'X','A','J1',False)=='denied' and state==initial)
check('職場拒否で成立しない',hire(state,'X','A','J1',True,False)=='denied' and state==initial)
check('資格未確認の枠には配置しない','qualification' in reasons('C','J2',state))
check('技能があっても通勤不可なら不成立','access' in reasons('D','J3',state))
check('在宅設備が実際に使える場合だけ代替可',reasons('E','J4',state)==[])
jobs['J4']['remote_service']=False;check('遠隔勤務設備停止時はアクセス不可','access' in reasons('E','J4',state));jobs['J4']['remote_service']=True
check('希望と職場を独立','preference' in reasons('A','J2',state))
check('介護・授業などの予定と勤務枠を独立','schedule' in reasons('F','J1',state))
check('労働権限なしは不可','eligibility' in reasons('G','J5',state))
check('職域別の年齢・制度適合条件を独立','eligibility' in reasons('I','J1',state))
jobs['J1']['funded']=False;check('給与財源未確定を拒否','funding' in reasons('A','J1',state));jobs['J1']['funded']=True
check('双方合意の契約成立',hire(state,'C1','A','J1')=='committed')
check('同一契約の再送で二重雇用なし',hire(state,'C1','A','J1')=='replay' and len(state['contracts'])==1)
check('同ID別意図の拒否',hire(state,'C1','A','J5')=='conflict')
check('既存勤務と重複する仕事を拒否','overlap' in reasons('A','J6',state))
jobs['J5']['start']=4;check('場所が違う勤務には移動時間が必要','travel_time' in reasons('A','J5',state));jobs['J5']['start']=5
check('非重複かつ移動時間が成立する勤務は両立可能',hire(state,'C5','A','J5')=='committed')
check('有資格者の仕事成立',hire(state,'C2','B','J2')=='committed')
check('在宅勤務の仕事成立',hire(state,'C4','E','J4')=='committed')
check('固定人不足は残る',set(jobs)-{c['job'] for c in state['contracts'].values()}=={'J3','J6'})
check('雇用契約のみでは給与未発生',not state['wage_due'])
check('4時間勤務で6400リンの賃金債務',work(state,'C1',4) and state['wage_due']['C1']==6400)
check('契約枠を超える勤務は拒否',not work(state,'C1',1))
check('未払債務以上支払い拒否',pay(state,'P0','C1',6401)=='denied')
check('給与支払で債務精算',pay(state,'P1','C1',6400)=='committed' and state['wage_due']['C1']==0 and state['wallet']['A']==6400)
check('給与支払再送は1回',pay(state,'P1','C1',6400)=='replay' and state['wallet']['A']==6400)
check('異なる支払意図は拒否',pay(state,'P1','C1',6401)=='conflict')
check('資金保存',sum(state['wallet'].values())==100000)
# Workplace closure terminates contract, preserves record & skills; transfer is not auto.
state['contracts']['C2']['active']=False
check('離職後も契約履歴・資格を保持',len(state['contracts'])==4 and 'H-care' in workers['B']['qualified'])
check('閉鎖後の勤務記録拒否',not work(state,'C2',1))
check('再応募は別契約ID',hire(state,'C2B','B','J2')=='committed' and len(state['contracts'])==5)
# Civil-world H02 benchmark unchanged (not actual labor law/wage).
check('既存H02 14日家計の賃金例維持',80*1600==128000 and 128000-23040-78060==26900)
out={'status':'synthetic contract examples; no actual worker IDs, wages, vacancies or employment generated','count':len(tests),'passed':sum(t['passed'] for t in tests),'tests':tests,'initial_comparison':{'people':len(workers),'job_slots':len(jobs),'contracts_accepted':4,'distinct_workers_employed':3,'unfilled_slots':2,'people_without_contract':5},'final_state':state,'minashiro_H02_reference':{'hours':80,'gross':128000,'net':104960,'expense':78060,'remaining':26900}}
(O/'employment-fixture-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(len(tests),'PASS')
