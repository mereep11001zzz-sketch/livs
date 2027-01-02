import pathlib,json
from verify_frontier_r18 import API,sha,jwrite
from verify_clock import clock
from verify_scheduler import sched
H=pathlib.Path(__file__).resolve().parent;D=H/'../contract/evidence/B-other';a=API(H/'liblivs_route_r18.so');s=a.state()
rows=[json.loads(x) for x in (D/'trace.jsonl').read_text().splitlines()];origin=rows[0]['clock'][3];assert a.clock_bind(s.p,0,origin)==0
checks=[]
def ck(n,v):checks.append({'name':n,'pass':bool(v)})
ck('B rejected at tick0',rows[0]['tick']==0 and rows[0]['result']=='denied_authority' and rows[0]['layout']=='B-full-test-room' and rows[0]['clock']==clock(s))
for r in rows[1:]:
 t=r['tick'];ck('before exact',r['scheduler_before']==sha(s.save()));ck('clock next',a.clock_sync(s.p,t)==0 and r['clock']==clock(s));ck('after exact',r['scheduler_after']==sha(s.save()))
 ck('no unauthorized task/booking/hold',r['schedule']==sched(s)==[0]*8 and r['tasks']==[] and r['hold']==0 and r['decisions']==0 and r['feedbacks']==0)
ck('B final checkpoint exact',s.save()==(D/'route.bin').read_bytes());q=a.state();ck('B reopen exact',q.load(s.save())==0 and q.save()==s.save())
r={'checks':len(checks),'failures':[x for x in checks if not x['pass']],'final_clock':clock(s),'trace_sha256':sha((D/'trace.jsonl').read_bytes()),'route_sha256':sha((D/'route.bin').read_bytes())}
jwrite(H/'B-AUTH-NEGATIVE.json',r);print(r);assert not r['failures']
