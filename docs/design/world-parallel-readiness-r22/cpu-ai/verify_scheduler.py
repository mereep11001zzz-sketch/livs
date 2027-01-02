import pathlib,ctypes as c,argparse
from verify_frontier_r22 import API,jwrite,sha,U,I
HERE=pathlib.Path(__file__).resolve().parent
def status(s,id,n,fn):o=(U*n)();assert fn(s.p,id,o)==0;return list(o)
def task(s,id):return status(s,id,12,s.a.task_status_id)
def effect(s,id):return status(s,id,6,s.a.effect_status)
def sched(s):
 o=(U*8)();assert s.a.schedule_status(s.p,o)==0;return list(o)
def add(s,id,px,fx,priority=0,important=0,allow=0,deadline=100,wait=1,effect_required=0):
 assert s.set_task(id,(px,0),(fx,0),allow,deadline,10,wait)==0
 assert s.a.set_priority(s.p,id,1,priority,important)==0
 assert s.a.set_effect(s.p,id,effect_required)==0
def act(s,t,pos,raw,truth=None):
 if truth is None:truth=raw
 assert s.a.select(s.p,t)==0
 o=(I*2)();assert s.a.active_primary(s.p,o)==0
 rc,dr=s.decide(t,(pos,0),tuple(o),len(raw),1,raw);assert rc==0
 goal=s.active()[0];new=pos+dr[0]*50;ok=int(dr==(0,0) or truth[new//50]==0)
 if not ok:new=pos
 progress=abs(pos-goal)-abs(new-goal)
 assert s.feedback(t,dr,ok,progress)==0
 return new,{'tick':t,'position':new,'move':dr,'active':sched(s)[0],'schedule':sched(s),'state':sha(s.save())}
def main():
 p=argparse.ArgumentParser();p.add_argument('--lib',type=pathlib.Path,default=HERE/'liblivs_route_r22.so');p.add_argument('--out',type=pathlib.Path,default=HERE);o=p.parse_args();a=API(o.lib);tests=[];evidence={}
 def ck(name,x):tests.append({'test':name,'pass':bool(x)})
 s=a.state();add(s,1,150,0,10);pos,r=act(s,0,0,[0]*4);ck('routine starts',pos==50 and r['active']==1)
 add(s,2,0,0,20);pos,r=act(s,1,pos,[0]*4);ck('routine auto switches no consult',pos==0 and r['active']==2 and sched(s)[5]==0)
 pos,r=act(s,2,pos,[0]*4);ck('resume lower ordinary same task',r['active']==1 and pos==50)
 add(s,3,150,0,30,1);pos,r=act(s,3,pos,[0]*4);ck('important becomes active',r['active']==3)
 add(s,4,0,0,40);pos,r=act(s,4,pos,[0]*4);ck('important promise consult one',r['active']==3 and sched(s)[2:6]==[3,4,1,1]);ck('important unmodified',task(s,3)[0]==3)
 # choose consultation before important reaches if need two steps; here arrives at t4.
 snap=s.save();q=a.state();ck('exact scheduler reopen',q.load(snap)==0 and q.save()==snap)
 ck('consult reject once',s.a.resolve_consult(s.p,1,0)==0);after=s.save();ck('reject duplicate immutable',s.a.resolve_consult(s.p,1,0)==0 and s.save()==after);ck('conflicting answer refused',s.a.resolve_consult(s.p,1,1)!=0 and s.save()==after)
 pos,r=act(s,5,pos,[0]*4);ck('ordinary starts once promise complete',r['active']==4 and sched(s)[5]==1)
 # longer active important promise, rejection holds vs approval switches
 for approve in [0,1]:
  s=a.state();add(s,10,350,0,10,1);pos,r=act(s,0,0,[0]*8)
  add(s,11,0,0,20);pos,r=act(s,1,pos,[0]*8);ck(f'consult emits once branch {approve}',sched(s)[2:6]==[10,11,1,1])
  pos,r=act(s,2,pos,[0]*8);ck(f'pending important continues {approve}',r['active']==10 and sched(s)[5]==1)
  assert s.a.resolve_consult(s.p,1,approve)==0
  pos,r=act(s,3,pos,[0]*8);ck(f'consult result decides {approve}',r['active']==(11 if approve else 10))
  pos,r=act(s,4,pos,[0]*8);ck(f'no repeated consultation {approve}',sched(s)[5]==1)
 # exact 4x1 revoke regression: primary blocked, fallback 100, move once then revoke, regrant
 s=a.state();add(s,20,150,100,allow=1);pos=0;rows=[]
 for t in range(5):
  if t==2:assert s.permission(20,1,0)==0
  if t==3:assert s.permission(20,2,1)==0
  pos,r=act(s,t,pos,[0,0,0,1]);rows.append(r|{'task':task(s,20)})
 ck('fallback starts physical move',rows[1]['position']==50 and rows[1]['task'][1]==3)
 ck('revoke denies movement',rows[2]['position']==50 and rows[2]['task'][1:3]==[2,9])
 ck('regrant reevaluates same fallback',rows[3]['position']==100 and rows[3]['task'][7]==1 and rows[3]['task'][8]==0)
 ck('no duplicate fallback arrival',rows[4]['position']==100 and rows[4]['task'][7]==1)
 evidence['revoke_regrant']=rows
 # effect after real navigation arrival, no implicit completion; deny then regrant
 s=a.state();add(s,30,50,0,10,effect_required=1);pos,r=act(s,0,0,[0]*4)
 ck('arrival separate from effect',task(s,30)[8]==1 and effect(s,30)[3]==0 and sched(s)[6]==0)
 ck('effect denied by default',s.a.can_effect(s.p,30,1)!=0)
 ck('effect permit revision1',s.a.set_effect_permission(s.p,30,1,1)==0 and s.a.can_effect(s.p,30,1)==0)
 ck('effect revoke revision2',s.a.set_effect_permission(s.p,30,2,0)==0 and s.a.can_effect(s.p,30,1)!=0)
 ck('effect unauthorized commit rejected',s.a.commit_effect(s.p,30,1,77)!=0 and effect(s,30)[3]==0)
 ck('effect regrant',s.a.set_effect_permission(s.p,30,3,1)==0)
 ck('receipt commit once',s.a.commit_effect(s.p,30,1,77)==0 and effect(s,30)[3:]==[1,77,1] and sched(s)[6]==1)
 b=s.save();ck('duplicate receipt same task idem',s.a.commit_effect(s.p,30,1,77)==0 and s.save()==b)
 ck('different receipt rejected',s.a.commit_effect(s.p,30,1,78)!=0 and s.save()==b)
 q=a.state();ck('effect/receipt exact reopen',q.load(b)==0 and q.save()==b)
 ck('tamper rejected',q.load(b[:-1]+bytes([b[-1]^1]))!=0 and q.save()==b)
 # ordinary arrived, revoked effect yields; regrant selects again without falsely completing.
 s=a.state();add(s,31,50,0,90,effect_required=1);add(s,32,150,0,10)
 assert s.a.set_effect_permission(s.p,31,1,1)==0
 pos,r=act(s,0,0,[0]*4);assert s.a.set_effect_permission(s.p,31,2,0)==0
 pos,r=act(s,1,pos,[0]*4)
 ck('ordinary revoked arrived yields next eligible',r['active']==32 and pos==100 and task(s,31)[8]==1 and sched(s)[6]==0)
 assert s.a.set_effect_permission(s.p,31,3,1)==0
 assert s.a.select(s.p,2)==0
 ck('reselected away from goal cannot effect before return',s.a.can_effect(s.p,31,2)!=0)
 pos,r=act(s,2,pos,[0]*4)
 ck('ordinary effect regrant reevaluates same ID',r['active']==31 and pos==50 and sched(s)[6]==0 and s.a.can_effect(s.p,31,3)==0)
 # important denied effect still requires one consultation before change.
 s=a.state();add(s,33,50,0,90,1,effect_required=1);add(s,34,150,0,10)
 assert s.a.set_effect_permission(s.p,33,1,1)==0
 pos,r=act(s,0,0,[0]*4);assert s.a.set_effect_permission(s.p,33,2,0)==0
 pos,r=act(s,1,pos,[0]*4)
 ck('important revoked arrival protects promise',r['active']==33 and sched(s)[2:6]==[33,34,1,1] and sched(s)[6]==0)
 s=a.state();add(s,40,150,0,deadline=2);add(s,41,100,0,deadline=100);pos=0
 for t in range(3):pos,r=act(s,t,pos,[0]*4)
 ck('deadline expires and next task active',task(s,40)[1]==5 and r['active']==41 and sched(s)[7]==1)
 jwrite(o.out/'SCHEDULER-TESTS.json',{'tests':tests,'pass':sum(t['pass'] for t in tests),'fail':sum(not t['pass'] for t in tests),'evidence':evidence})
 print([(t['test'],t['pass']) for t in tests if not t['pass']]);return int(any(not t['pass'] for t in tests))
if __name__=='__main__':raise SystemExit(main())
