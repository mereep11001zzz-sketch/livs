import argparse,pathlib,json,ctypes as c
from verify_frontier_r19 import API,jwrite,sha,U,I
from verify_scheduler import add,task,effect,sched
HERE=pathlib.Path(__file__).resolve().parent
def clock(s):
 o=(U*4)();assert s.a.clock_status(s.p,o)==0;return list(o)
def window(s,id):
 o=(U*8)();assert s.a.window_status(s.p,id,o)==0;return list(o)
def sync(s,t):
 for i in range(clock(s)[1]+1,t+1):assert s.a.clock_sync(s.p,i)==0
def act(s,t,pos,raw,finish_after=0):
 sync(s,t);assert s.a.select(s.p,t)==0
 if not sched(s)[0]:return pos,(0,0)
 o=(I*2)();assert s.a.active_primary(s.p,o)==0
 rc,dr=s.decide(t,(pos,0),tuple(o),len(raw),1,raw);assert rc==0
 goal=s.active()[0];new=pos+dr[0]*50;ok=int(dr==(0,0) or raw[new//50]==0)
 if not ok:new=pos
 sync(s,t+finish_after)
 assert s.feedback(t,dr,ok,abs(pos-goal)-abs(new-goal))==0
 return new,dr
def main():
 pa=argparse.ArgumentParser();pa.add_argument('--lib',type=pathlib.Path,default=HERE/'liblivs_route_r19.so');pa.add_argument('--out',type=pathlib.Path,default=HERE);p=pa.parse_args();a=API(p.lib);tests=[];evidence={}
 def ck(label,result):tests.append({'test':label,'pass':bool(result)})
 s=a.state();ck('clock binds one epoch',a.clock_bind(s.p,0,0)==0);b=s.save()
 ck('same epoch duplicate exact',a.clock_bind(s.p,0,0)==0 and s.save()==b)
 ck('different epoch denied',a.clock_bind(s.p,0,1)!=0 and s.save()==b)
 ck('jump denied',a.clock_sync(s.p,2)!=0 and s.save()==b)
 ck('first tick exact',a.clock_sync(s.p,1)==0 and clock(s)==[1,1,24,0])
 b=s.save();ck('duplicate tick exact',a.clock_sync(s.p,1)==0 and s.save()==b)
 ck('stale tick denied',a.clock_sync(s.p,0)!=0 and s.save()==b)
 sync(s,60);ck('60Hz one real second exact',clock(s)[2]==1440)
 sync(s,666000);ck('185 real minutes exact one 86400s world day',clock(s)[2]==86400*185)
 ck('365-day exact tick arithmetic independent',666000*365*24==365*86400*185)
 b=s.save();q=a.state();ck('clock exact checkpoint reopen',q.load(b)==0 and q.save()==b)
 ck('clock state tamper rejected',q.load(b[:-1]+bytes([b[-1]^1]))!=0 and q.save()==b)
 # Future window excludes higher priority until open, then ordinary automatic switch.
 s=a.state();assert a.clock_bind(s.p,0,0)==0
 add(s,1,200,0,10);assert a.set_window(s.p,1,0,1000,0,0)==0
 add(s,2,0,0,20);assert a.set_window(s.p,2,72,144,0,0)==0
 pos=0;rows=[]
 for t in range(6):
  pos,dr=act(s,t,pos,[0]*5);rows.append({'tick':t,'clock':clock(s),'schedule':sched(s),'pos':pos,'dir':dr})
 ck('future higher priority cannot preempt until open',all(r['schedule'][0]==1 for r in rows[:3]))
 ck('window opens exactly at q72',rows[3]['schedule'][0]==2)
 ck('window close excludes late task',rows[5]['schedule'][0]==2 and task(s,2)[8]==1 or task(s,2)[1]==5)
 evidence['window_arbitration']=rows
 # Future-only scheduler has no active ID until open.
 s=a.state();assert a.clock_bind(s.p,0,0)==0;add(s,3,50,0,10);assert a.set_window(s.p,3,48,96,0,0)==0
 assert a.select(s.p,0)==0;ck('future-only no active task',sched(s)[0]==0)
 pos,dr=act(s,2,0,[0]*3);ck('opens with physical arrival',pos==50 and task(s,3)[8]==1)
 sync(s,5);assert a.select(s.p,5)==0;ck('completed task never becomes expired',sched(s)[6:]==[1,0])
 # clock pending multi physical ticks, late arrival cannot count.
 s=a.state();assert a.clock_bind(s.p,0,0)==0;add(s,4,50,0,10);assert a.set_window(s.p,4,0,48,0,0)==0
 assert a.select(s.p,0)==0;rc,dr=s.decide(0,(0,0),(50,0),2,1,[0,0]);assert rc==0
 sync(s,1);b=s.save();ck('pending route can advance physical clock',clock(s)[1]==1)
 ck('original proposal idempotent while pending',s.decide(0,(0,0),(50,0),2,1,[0,0])==(0,dr) and s.save()==b)
 ck('cannot issue second proposal during pending',s.decide(1,(0,0),(50,0),2,1,[0,0])[0]!=0 and s.save()==b)
 q=a.state();ck('pending across clock sync exact reopen',q.load(b)==0 and q.save()==b)
 sync(s,2);ck('late physical displacement accepted but task expired',s.feedback(0,dr,1,50)==0 and task(s,4)[1]==5 and task(s,4)[8]==0)
 b=s.save();ck('duplicate old feedback no change',s.feedback(0,dr,1,50)==0 and s.save()==b)
 # actual action duration and reservation, permission interruption; use future multiple steps.
 s=a.state();assert a.clock_bind(s.p,0,100)==0;add(s,5,50,0,10,effect_required=1)
 assert a.set_window(s.p,5,100,1000,72,77)==0
 b=s.save();ck('window config idem',a.set_window(s.p,5,100,1000,72,77)==0 and s.save()==b)
 ck('same ID cannot rewrite promise window',a.set_window(s.p,5,101,1000,72,77)!=0 and s.save()==b)
 assert a.set_effect_permission(s.p,5,1,1)==0
 pos,dr=act(s,0,0,[0]*3);assert pos==50;sync(s,1)
 ck('arrival distinct from duration completion',task(s,5)[8]==1 and sched(s)[6]==0 and window(s,5)[6]==0)
 ck('no reservation no commit',a.commit_effect(s.p,5,1,501)!=0)
 ck('begin reserves specific resource',a.begin_effect(s.p,5,1)==0 and window(s,5)[4:6]==[1,124])
 b=s.save();ck('same begin exact',a.begin_effect(s.p,5,1)==0 and s.save()==b)
 ck('only committed tick accrues 24q',a.effect_step(s.p,5,1,1)==0 and window(s,5)[6]==24)
 b=s.save();ck('duplicate actual step exact',a.effect_step(s.p,5,1,1)==0 and s.save()==b)
 ck('conflicting duplicate effect step refused',a.effect_step(s.p,5,1,0)!=0 and s.save()==b)
 sync(s,2);ck('denied/no actual step accrues zero',a.effect_step(s.p,5,2,0)==0 and window(s,5)[6]==24)
 sync(s,3);assert a.set_effect_permission(s.p,5,2,0)==0
 ck('revoke releases resource and retains already executed time',window(s,5)[4]==0 and window(s,5)[6]==24)
 ck('revoked effect denied',a.effect_step(s.p,5,3,1)!=0)
 sync(s,5);assert a.set_effect_permission(s.p,5,3,1)==0
 ck('regrant alone does not reserve',window(s,5)[4]==0 and a.effect_step(s.p,5,5,1)!=0)
 ck('explicit fresh begin resumes same resource',a.begin_effect(s.p,5,5)==0 and window(s,5)[4:7]==[1,220,24])
 assert a.effect_step(s.p,5,5,1)==0;sync(s,6)
 ck('elapsed clock cannot fake missing duration',a.commit_effect(s.p,5,6,501)!=0 and window(s,5)[6]==48)
 assert a.effect_step(s.p,5,6,1)==0;sync(s,7)
 ck('duration actual committed and receipt complete once',a.commit_effect(s.p,5,7,501)==0 and sched(s)[6]==1 and window(s,5)[4]==0 and window(s,5)[6]==72)
 b=s.save();ck('receipt duplicate no duration mutation',a.commit_effect(s.p,5,7,501)==0 and s.save()==b)
 ck('different receipt not duplicate',a.commit_effect(s.p,5,7,502)!=0 and s.save()==b)
 q=a.state();ck('window+receipt restore exact',q.load(b)==0 and q.save()==b)
 evidence['effect_final']={'clock':clock(s),'window':window(s,5),'task':task(s,5),'effect':effect(s,5)}
 # close half-open, expired even if effect not complete.
 s=a.state();assert a.clock_bind(s.p,0,0)==0;add(s,6,0,0,10,effect_required=1);assert a.set_window(s.p,6,0,72,24,77)==0;assert a.set_effect_permission(s.p,6,1,1)==0
 pos,dr=act(s,0,0,[0]*3);sync(s,1);assert a.begin_effect(s.p,6,1)==0;assert a.effect_step(s.p,6,1,1)==0
 sync(s,3);ck('half-open close denies commit and releases reservation',a.commit_effect(s.p,6,3,601)!=0 and window(s,6)[4]==0 and sched(s)[7]==1)
 # window start triggers only one important promise consultation
 s=a.state();assert a.clock_bind(s.p,0,0)==0;add(s,7,350,0,10,important=1);assert a.set_window(s.p,7,0,2000,0,0)==0
 add(s,8,0,0,20);assert a.set_window(s.p,8,48,1500,0,0)==0
 pos=0
 for t in range(4):pos,dr=act(s,t,pos,[0]*8)
 ck('future window consultation only after open once',sched(s)[2:6]==[7,8,1,1])
 assert a.resolve_consult(s.p,1,0)==0;pos,dr=act(s,4,pos,[0]*8);ck('reject keeps earlier promise',sched(s)[0]==7 and sched(s)[5]==1)
 # unresolved consultation becomes obsolete at incoming window close, original promise remains.
 s=a.state();assert a.clock_bind(s.p,0,0)==0;add(s,9,350,0,10,important=1);assert a.set_window(s.p,9,0,2000,0,0)==0
 add(s,10,0,0,20);assert a.set_window(s.p,10,48,96,0,0)==0
 pos=0
 for t in range(5):pos,dr=act(s,t,pos,[0]*8)
 ck('expired proposed consultation cancelled without changing original',sched(s)[0]==9 and sched(s)[2:6]==[0,0,1,1] and task(s,10)[1]==5)
 jwrite(p.out/'CLOCK-TESTS.json',{'tests':tests,'pass':sum(x['pass'] for x in tests),'fail':sum(not x['pass'] for x in tests),'evidence':evidence});print([(x['test'],x['pass']) for x in tests if not x['pass']]);return int(any(not x['pass'] for x in tests))
if __name__=='__main__':raise SystemExit(main())
