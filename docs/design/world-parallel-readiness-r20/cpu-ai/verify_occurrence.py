import pathlib,argparse,ctypes as c
from verify_frontier_r20 import API,jwrite,sha,U,I
from verify_scheduler import add,task,effect,sched
from verify_clock import clock,window,sync,act
HERE=pathlib.Path(__file__).resolve().parent
MONTHS=[31,28,31,30,31,30,31,31,30,31,30,31];DAYQ=86400*185
def expected_q(date,offset):
 y,m,d,h,mi,se=date
 return (((y-2301)*365+sum(MONTHS[:m-1])+d-1)*86400+h*3600+mi*60+se-offset*60)*185
def toq(a,date,offset):
 o=U(0);rc=a.civil_to_q(*date,offset,c.byref(o));return rc,o.value
def civil(a,q,offset):
 o=(I*7)();rc=a.civil_from_q(q,offset,o);return rc,list(o)
def occ(s,id):
 o=(U*8)();assert s.a.occurrence_status(s.p,id,o)==0;return list(o)
def setocc(s,id,oid,op,cl,policy=0,duration=24,grace=0,offset=120,calendar=1,zone=1,resource=71):
 return s.a.set_occurrence(s.p,id,oid,calendar,zone,offset,(I*6)(*op),(I*6)(*cl),duration,resource,policy,grace)
def main():
 p=argparse.ArgumentParser();p.add_argument('--lib',type=pathlib.Path,default=HERE/'liblivs_route_r20.so');p.add_argument('--out',type=pathlib.Path,default=HERE);args=p.parse_args();a=API(args.lib);tests=[];evidence={}
 def ck(label,ok):tests.append({'test':label,'pass':bool(ok)})
 epoch=[2301,1,1,0,0,0];close=[2302,1,1,0,0,0];op=[2301,12,31,23,58,0];cq=expected_q(close,120);origin=cq-925
 ck('epoch zero standard',toq(a,epoch,0)==(0,0))
 ck('negative viewer at epoch previous year',civil(a,0,-180)==(0,[2300,12,31,21,0,0,0]))
 ck('absolute year boundary arithmetic',toq(a,close,120)==(0,cq))
 ck('standard Dec31 21:59:55 exact',toq(a,[2301,12,31,21,59,55],0)==(0,origin))
 ck('invalid month/day/no leap denied',all(toq(a,x,0)[0]!=0 for x in [[2301,2,29,0,0,0],[2304,2,29,0,0,0],[2301,4,31,0,0,0],[2301,13,1,0,0,0],[2301,1,1,24,0,0],[2301,1,1,0,60,0],[2301,1,1,0,0,60],[0,1,1,0,0,0]]))
 ck('invalid offsets denied',toq(a,close,841)[0]!=0 and civil(a,cq,-721)[0]!=0)
 ck('negative absolute timestamp denied',toq(a,[2300,12,31,23,59,59],0)[0]!=0)
 # exhaustive 4 years valid days x offsets independent expected and exact roundtrip.
 n=0;bad=0
 for y in range(2302,2306):
  for m,length in enumerate(MONTHS,1):
   for d in range(1,length+1):
    for z in [-720,-180,0,120,840]:
     date=[y,m,d,12,34,56];q=expected_q(date,z);n+=1
     bad+=int(toq(a,date,z)!=(0,q) or civil(a,q+184,z)!=(0,date+[184]))
 ck('all valid date/offset round trip',bad==0 and n==7300)
 evidence['civil_roundtrips']={'count':n,'mismatches':bad}
 # authority q boundary and different viewer date
 s=a.state();assert a.clock_bind(s.p,0,origin)==0
 add(s,1,0,0,10,effect_required=1);assert setocc(s,1,101,close,[2302,1,1,0,2,0],duration=24)==0
 # future task cannot start prior to open
 assert a.set_effect_permission(s.p,1,1,1)==0
 rows=[]
 for t in [0,38,39,40]:
  sync(s,t);q=clock(s)[2];b=s.save()
  v=civil(a,q,120);w=civil(a,q,-180);std=civil(a,q,0);ck(f'pure viewer conversion no mutation tick{t}',s.save()==b)
  assert a.select(s.p,t)==0
  rows.append({'tick':t,'q':q,'venue':v[1],'viewer':w[1],'standard':std[1],'selected':sched(s)[0]})
 ck('last pre tick38 venue previous year',rows[1]['venue']==[2301,12,31,23,59,59,172] and rows[1]['selected']==0)
 ck('first post tick39 venue new year, viewer old year',rows[2]['venue']==[2302,1,1,0,0,0,11] and rows[2]['viewer']==[2301,12,31,19,0,0,11] and rows[2]['selected']==1)
 ck('clock no forced jump',rows[2]['q']-rows[1]['q']==24)
 evidence['rollover']=rows
 # occurrence identity immutable and unique across tasks
 s=a.state();assert a.clock_bind(s.p,0,origin)==0;add(s,2,0,0,10,effect_required=1)
 assert setocc(s,2,202,op,close,policy=1,duration=120,grace=2000)==0
 b=s.save();ck('occurrence exact same registration replay',setocc(s,2,202,op,close,policy=1,duration=120,grace=2000)==0 and s.save()==b)
 ck('no zone revision rewrite',setocc(s,2,202,op,close,policy=1,duration=120,grace=2000,zone=2)!=0 and s.save()==b)
 ck('no display timezone rewriting venue',setocc(s,2,202,op,close,policy=1,duration=120,grace=2000,offset=-180)!=0 and s.save()==b)
 add(s,3,0,0,1,effect_required=1);b=s.save();ck('occurrence cannot duplicate in another stable task',setocc(s,3,202,op,close,policy=1,duration=120,grace=2000)!=0 and s.save()==b)
 # matched existing admission and strict, both same time/window, arrival already physically at goal.
 for policy in [0,1]:
  s=a.state();assert a.clock_bind(s.p,0,origin)==0;add(s,4,0,0,20,effect_required=1)
  assert setocc(s,4,404,op,close,policy=policy,duration=120,grace=1200 if policy else 0)==0
  assert a.set_effect_permission(s.p,4,1,1)==0
  pos,dr=act(s,0,0,[0,0]);sync(s,33);assert a.begin_effect(s.p,4,33)==0
  for t in range(33,37):
   sync(s,t);assert a.effect_step(s.p,4,t,1)==0
  ck(f'actual pre-close partial duration policy{policy}',window(s,4)[6]==96 and occ(s,4)[7]==1)
  sync(s,39);b=s.save();q=a.state();ck(f'rollover reservation checkpoint exact policy{policy}',q.load(b)==0 and q.save()==b)
  ck(f'post-close new begin denied policy{policy}',a.begin_effect(s.p,4,39)!=0 and s.save()==b)
  if policy:
   ck('existing reservation remains allowed in grace',window(s,4)[4]==1 and a.can_effect(s.p,4,39)==0)
   ck('existing authorized step after close',a.effect_step(s.p,4,39,1)==0 and window(s,4)[6]==120)
   sync(s,40);ck('existing effect completes exactly once during grace',a.commit_effect(s.p,4,40,404)==0 and sched(s)[6]==1 and window(s,4)[4]==0)
   b=s.save();ck('duplicate receipt remains identical',a.commit_effect(s.p,4,40,404)==0 and s.save()==b)
  else:
   ck('strict close releases reservation',window(s,4)[4]==0 and a.can_effect(s.p,4,39)!=0)
   ck('strict postclose step/commit denied',a.effect_step(s.p,4,39,1)!=0 and a.commit_effect(s.p,4,39,404)!=0 and sched(s)[7]==1)
  evidence[f'policy_{policy}']={'clock':clock(s),'occurrence':occ(s,4),'window':window(s,4),'effect':effect(s,4),'schedule':sched(s)}
 # New effect admission after close, even with same occurrence and grace, impossible.
 s=a.state();assert a.clock_bind(s.p,0,origin)==0;add(s,5,0,0,10,effect_required=1);assert setocc(s,5,505,op,close,policy=1,duration=24,grace=1200)==0;assert a.set_effect_permission(s.p,5,1,1)==0
 pos,dr=act(s,0,0,[0,0]);sync(s,39)
 ck('arrived but never reserved before close cannot admit',a.begin_effect(s.p,5,39)!=0 and occ(s,5)[7]==0 and window(s,5)[4]==0)
 # revoke in grace terminates finish eligibility; no late regrant.
 s=a.state();assert a.clock_bind(s.p,0,origin)==0;add(s,6,0,0,10,effect_required=1);assert setocc(s,6,606,op,close,policy=1,duration=24,grace=1200)==0;assert a.set_effect_permission(s.p,6,1,1)==0
 pos,dr=act(s,0,0,[0,0]);sync(s,34);assert a.begin_effect(s.p,6,34)==0;sync(s,39)
 ck('explicit revocation in grace releases existing admission',a.set_effect_permission(s.p,6,2,0)==0 and window(s,6)[4]==0)
 ck('no late regrant or re-admission',a.set_effect_permission(s.p,6,3,1)!=0 and a.begin_effect(s.p,6,39)!=0)
 # grace end exclusive and no receipt after deadline.
 s=a.state();assert a.clock_bind(s.p,0,origin)==0;add(s,7,0,0,10,effect_required=1);assert setocc(s,7,707,op,close,policy=1,duration=24,grace=24)==0;assert a.set_effect_permission(s.p,7,1,1)==0
 pos,dr=act(s,0,0,[0,0]);sync(s,34);assert a.begin_effect(s.p,7,34)==0;assert a.effect_step(s.p,7,34,1)==0;sync(s,40)
 ck('grace expiration releases and denies completion',window(s,7)[4]==0 and a.commit_effect(s.p,7,40,707)!=0 and sched(s)[7]==1)
 jwrite(args.out/'OCCURRENCE-TESTS.json',{'pass':sum(x['pass'] for x in tests),'fail':sum(not x['pass'] for x in tests),'tests':tests,'evidence':evidence})
 print([(x['test'],x['pass']) for x in tests if not x['pass']]);return int(any(not x['pass'] for x in tests))
if __name__=='__main__':raise SystemExit(main())
