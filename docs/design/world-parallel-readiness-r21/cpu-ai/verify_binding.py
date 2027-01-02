import argparse,pathlib,ctypes as c
from verify_frontier_r21 import API,jwrite,sha,U,I
from verify_scheduler import add,sched,task,effect
from verify_clock import act,sync,clock,window
from verify_occurrence import setocc,occ,expected_q
HERE=pathlib.Path(__file__).resolve().parent
def binding(s,id):
 o=(U*10)();p=(c.c_int64*3)();assert s.a.binding_status(s.p,id,o,p)==0;return list(o),list(p)
def begin(s,i,t,tuple_,pose,baseline):
 return s.a.begin_bound(s.p,i,t,*tuple_,(c.c_int64*3)(*pose),baseline)
def main():
 p=argparse.ArgumentParser();p.add_argument('--lib',type=pathlib.Path,default=HERE/'liblivs_route_r21.so');p.add_argument('--out',type=pathlib.Path,default=HERE);a=API(p.parse_args().lib);o=p.parse_args().out
 tests=[];ev={}
 def ck(n,v):tests.append({'test':n,'pass':bool(v)})
 close=[2302,1,1,0,0,0];op=[2301,12,31,23,58,0];end=[2302,1,1,0,2,0];cq=expected_q(close,120);origin=cq-925
 s=a.state();assert a.clock_bind(s.p,0,origin)==0
 TA=(101,1001,1);SA=(101,1002,2);TB=(102,1003,3)
 for i,tup,pr in [(18001,TA,90),(18002,SA,70),(18003,TB,80)]:
  add(s,i,0,0,pr,effect_required=1)
  assert setocc(s,i,170000+i,op if i==18001 else close,close if i==18001 else end,policy=1 if i==18001 else 0,duration=48,grace=1200 if i==18001 else 0,resource=tup[0])==0
  assert a.set_binding(s.p,i,*tup)==0 and a.set_effect_permission(s.p,i,1,1)==0
 b=s.save();ck('binding same stable tuple replay exact',a.set_binding(s.p,18001,*TA)==0 and s.save()==b)
 ck('same occurrence cannot rewrite object or grant',a.set_binding(s.p,18001,102,1001,1)!=0 and a.set_binding(s.p,18001,101,1002,1)!=0 and s.save()==b)
 ck('future successor cannot book before open',a.book_bound(s.p,18002,0,*SA)!=0 and a.book_bound(s.p,18003,0,*TB)!=0 and s.save()==b)
 ck('wrong booking grant/lease denied',a.book_bound(s.p,18001,0,101,1002,1)!=0 and a.book_bound(s.p,18001,0,101,1001,2)!=0 and s.save()==b)
 ck('initial A calendar booking',a.book_bound(s.p,18001,0,*TA)==0)
 b=s.save();ck('same booking replay exact',a.book_bound(s.p,18001,0,*TA)==0 and s.save()==b)
 pos,dr=act(s,0,0,[0,0]);sync(s,33)
 ck('arrival/booking separate physical hold',binding(s,18001)[0][8]==1 and binding(s,18001)[0][4]==0 and task(s,18001)[8]==1)
 ck('generic unbound effect API cannot bypass binding',a.begin_effect(s.p,18001,33)!=0 and a.can_effect(s.p,18001,33)!=0)
 ck('begin exact measured target pose token',begin(s,18001,33,TA,[100,400,200],111)==0 and binding(s,18001)==([101,1001,1,111,1,0,0,33,1,0],[100,400,200]))
 b=s.save();ck('same baseline replay exact',begin(s,18001,33,TA,[100,400,200],111)==0 and s.save()==b)
 ck('wrong baseline pose or token denied',begin(s,18001,33,TA,[101,400,200],111)!=0 and begin(s,18001,33,TA,[100,400,200],112)!=0 and s.save()==b)
 ck('object B incidental action credit denied',a.bound_step(s.p,18003,33,*TB,1)!=0 and a.bound_step(s.p,18001,33,102,1001,1,1)!=0 and s.save()==b)
 ck('generic effect step and receipt bypass denied',a.effect_step(s.p,18001,33,1)!=0 and a.commit_effect(s.p,18001,33,555)!=0 and s.save()==b)
 ck('A contact step exact',a.can_bound(s.p,18001,33,*TA)==0 and a.bound_step(s.p,18001,33,*TA,1)==0)
 sync(s,34);assert a.bound_step(s.p,18001,34,*TA,1)==0;sync(s,39)
 ck('prior A hold persists in explicit grace',binding(s,18001)[0][4]==1 and a.can_bound(s.p,18001,39,*TA)==0)
 ck('adjacent successor calendar-valid independent booking',a.book_bound(s.p,18002,39,*SA)==0 and binding(s,18002)[0][8]==1)
 ck('separate B booking calendar-valid despite A hold',a.book_bound(s.p,18003,39,*TB)==0 and binding(s,18003)[0][8]==1)
 assert a.select(s.p,39)==0
 ck('physical readiness keeps active old A despite calendar booking',sched(s)[0]==18001 and begin(s,18002,39,SA,[101,400,200],222)!=0 and begin(s,18003,39,TB,[340,400,300],333)!=0)
 b=s.save();q=a.state();ck('save/reopen held A and two successor bookings exact',q.load(b)==0 and q.save()==b)
 ck('old receipt cannot cross task/object/grant',a.commit_bound(s.p,18002,39,*SA,111,555)!=0 and a.commit_bound(s.p,18003,39,*TB,111,555)!=0 and s.save()==b)
 ck('A completes its own receipt',a.commit_bound(s.p,18001,39,*TA,111,555)==0 and binding(s,18001)[0][4:7]==[1,1,555])
 sync(s,40);assert a.select(s.p,40)==0
 ck('A completion does not imply physical release',sched(s)[0]==18001 and begin(s,18003,40,TB,[340,400,300],333)!=0)
 b=s.save();ck('wrong object/grant/lease release denied',a.release_bound(s.p,18001,40,*SA)!=0 and a.release_bound(s.p,18001,40,*TB)!=0 and s.save()==b)
 ck('exact release clears A hold',a.release_bound(s.p,18001,40,*TA)==0 and binding(s,18001)[0][4]==0)
 b=s.save();ck('release exact duplicate no mutation',a.release_bound(s.p,18001,40,*TA)==0 and s.save()==b)
 sync(s,41);pos,dr=act(s,41,0,[0,0]);sync(s,42)
 ck('B higher priority selected only after A released',sched(s)[0]==18003 and task(s,18003)[8]==1)
 ck('B cannot reuse A baseline',begin(s,18003,42,TB,[340,400,300],111)!=0)
 ck('B own measured post-incidental baseline',begin(s,18003,42,TB,[340,400,300],333)==0 and binding(s,18003)[1]==[340,400,300])
 b=s.save();ck('stale old A release at new tick no effect on B',a.release_bound(s.p,18001,42,*TA)!=0 and binding(s,18003)[0][4]==1 and s.save()==b)
 ck('incidental B movement before hold has no credited duration',window(s,18003)[6]==0 and a.commit_bound(s.p,18003,42,*TB,333,556)!=0 and s.save()==b)
 ck('B wrong object/baseline or A receipt rejected',a.commit_bound(s.p,18003,42,*TA,333,556)!=0 and a.commit_bound(s.p,18003,42,*TB,111,556)!=0)
 assert a.bound_step(s.p,18003,42,*TB,1)==0;sync(s,43);assert a.bound_step(s.p,18003,43,*TB,1)==0;sync(s,44)
 ck('A receipt global uniqueness rejects B reuse even duration met',a.commit_bound(s.p,18003,44,*TB,333,555)!=0)
 ck('B own unique receipt only after its own steps',a.commit_bound(s.p,18003,44,*TB,333,556)==0 and binding(s,18003)[0][6]==556)
 assert a.release_bound(s.p,18003,44,*TB)==0;sync(s,45);pos,dr=act(s,45,0,[0,0]);sync(s,46)
 ck('adjacent successor A action independent new grant/baseline',sched(s)[0]==18002 and begin(s,18002,46,SA,[151,400,200],222)==0)
 b=s.save();ck('previous object A release cannot clear successor same object',a.release_bound(s.p,18001,46,*TA)!=0 and binding(s,18002)[0][4]==1 and s.save()==b)
 ck('previous A receipt cannot complete successor same object',a.commit_bound(s.p,18002,46,*SA,111,555)!=0 and s.save()==b)
 ck('second successor held with its own baseline',binding(s,18002)[1]==[151,400,200] and window(s,18002)[6]==0)
 q=a.state();ck('full multi-object successor state exact reopen',q.load(b)==0 and q.save()==b)
 ev['final']={str(i):{'binding':binding(s,i),'task':task(s,i),'effect':effect(s,i),'window':window(s,i)} for i in [18001,18002,18003]}
 # A calendar booking may occur while another route intent is pending; no physical hold or intent mutation.
 s=a.state();assert a.clock_bind(s.p,0,origin)==0
 for i,tup,priority in [(10,TA,90),(11,TB,80)]:
  add(s,i,100,0,priority,effect_required=1)
  assert setocc(s,i,190000+i,op,close,policy=1,duration=48,grace=1200,resource=tup[0])==0
  assert a.set_binding(s.p,i,*tup)==0 and a.set_effect_permission(s.p,i,1,1)==0
 assert a.select(s.p,0)==0;rc,dr=s.decide(0,(0,0),(100,0),3,1,[0,0,0]);assert rc==0
 ck('calendar booking independent even during pending physical route',a.book_bound(s.p,11,0,*TB)==0 and binding(s,11)[0][8]==1 and sched(s)[0]==10)
 ck('booking during pending does not change original intent',s.decide(0,(0,0),(100,0),3,1,[0,0,0])==(0,dr) and s.feedback(0,dr,1,50)==0)
 jwrite(o/'BINDING-TESTS.json',{'pass':sum(x['pass'] for x in tests),'fail':sum(not x['pass'] for x in tests),'tests':tests,'evidence':ev})
 print([(x['test'],x['pass']) for x in tests if not x['pass']]);return int(any(not x['pass'] for x in tests))
if __name__=='__main__':raise SystemExit(main())
