import ctypes as c,pathlib,argparse
from verify_frontier_r23 import jwrite,U,I,P,SZ
from verify_slot import State
H=pathlib.Path(__file__).resolve().parent;L=c.c_int64
class Sync:
 def __init__(self,lib):
  self.a=c.CDLL(str(lib));base=[P,U,U,U,U];actor=base+[U,U,U]
  specs=[('create',[],P),('destroy',[P],None),('bind_clock',[P,U,U],I),('sync',[P,U],I),('clock_status',[P,c.POINTER(U)],I),('register',[P,U,U],I),('invite',actor+[U,U],I),('consent',actor+[I],I),('begin',actor+[U,L,L],I),('can_use',actor,I),('sample',base+[U,U,U,U,U,U,U,I,I,U,U,U,I,I],I),('contribute',actor+[U,U],I),('commit',base+[U,U],I),('release',actor,I),('status',[P,U,U,U,c.POINTER(U)],I),('actor_status',[P,U,U,U,U,c.POINTER(U)],I),('progress',[P,U,U,U,c.POINTER(U)],I),('save',[P,P,SZ],SZ),('load',[P,P,SZ],I)]
  for n,args,ret in specs:
   f=getattr(self.a,'livs_r23_sync_'+n);f.argtypes=args;f.restype=ret;setattr(self,n,f)
 def state(self):return State(self)
def main():
 p=argparse.ArgumentParser();p.add_argument('--lib',type=pathlib.Path,default=H/'liblivs_route_r23.so');p.add_argument('--out',type=pathlib.Path,default=H);o=p.parse_args();a=Sync(o.lib);tests=[];ev={}
 def ck(n,x):tests.append({'test':n,'pass':bool(x)})
 def setup():
  s=a.state();assert s.call('bind_clock',0,0)==0 and s.call('register',101,1)==0;return s
 def call(s,n,t,ac,*args,id=10,gen=1,g=None):
  return s.call(n,t,101,1,id,ac,1000*gen+ac if g is None else g,gen,*args)
 def init(s,t=0,id=10,gen=1,b=10,caps=(50000,90000),d=10000):
  for ac,cap in zip((1,2),caps):assert call(s,'invite',t,ac,cap,d,id=id,gen=gen)==0
  for ac in (1,2):assert call(s,'consent',t,ac,1,id=id,gen=gen)==0
  for ac in (1,2):assert call(s,'begin',t,ac,b,0,100,id=id,gen=gen)==0
 def sample(s,t,f1=40000,f2=80000,bench=0,geo=1,stable=1,c1=1,c2=1,id=10,gen=1,b=10,swap=False):
  x=(1,1000*gen+1,gen,2,1000*gen+2,gen,c1,c2,f1,f2)
  if swap:x=x[3:6]+x[:3]+(c2,c1,f2,f1)
  return s.call('sample',t,101,1,id,b,*x,bench,geo,stable)
 def st(s,id=10):return s.get('status',12,101,1,id)
 def actor(s,ac,id=10):return s.get('actor_status',12,101,1,id,ac)
 def pr(s,id=10):return s.get('progress',4,101,1,id)
 def neg(s,n,f):
  q=s.save();ck(n,f()<0 and s.save()==q)
 def run(s,start,end,**kwargs):
  for t in range(start,end+1):s.advance(t);assert sample(s,t,**kwargs)==0
 s=setup();assert call(s,'invite',0,1,50000,10000)==0;assert call(s,'invite',0,2,90000,10000)==0
 neg(s,'third actor cannot enter',lambda:call(s,'invite',0,3,90000,10000))
 neg(s,'wrong grant consent denied',lambda:call(s,'consent',0,1,1,g=1002))
 assert call(s,'consent',0,1,1)==0
 neg(s,'one consent not enough',lambda:call(s,'begin',0,1,10,0,100))
 assert call(s,'consent',0,2,1)==0;assert call(s,'begin',0,1,10,0,100)==0
 neg(s,'mismatched shared pose denied',lambda:call(s,'begin',0,2,10,1,100))
 neg(s,'use requires both begin',lambda:call(s,'can_use',0,1))
 assert call(s,'begin',0,2,10,0,100)==0
 ck('both ready after same baseline',call(s,'can_use',0,1)==call(s,'can_use',0,2)==0)
 neg(s,'no sampling at begin tick',lambda:sample(s,0))
 run(s,1,29)
 ck('29 stable samples insufficient',pr(s)==[29,29,29,30])
 neg(s,'premature receipt denied',lambda:call(s,'contribute',29,1,10,101))
 neg(s,'premature outcome denied',lambda:s.call('commit',29,101,1,10,10,100))
 s.advance(30);ck('30 simultaneous samples threshold',sample(s,30)==0 and pr(s)==[30,30,30,30])
 q=s.save();ck('duplicate exact/permuted sample no extra credit',sample(s,30,swap=True)==0 and s.save()==q)
 neg(s,'conflicting same tick force denied',lambda:sample(s,30,f1=39000))
 ck('both actor independent force sums',actor(s,1)[8:10]==[30,1200000] and actor(s,2)[8:10]==[30,2400000])
 ck('actor1 receipt',call(s,'contribute',30,1,10,101)==0)
 neg(s,'one receipt cannot commit',lambda:s.call('commit',30,101,1,10,10,100))
 neg(s,'shared baseline cannot be receipt',lambda:call(s,'contribute',30,2,10,10))
 neg(s,'actor1 receipt cannot be reused',lambda:call(s,'contribute',30,2,10,101))
 ck('actor2 receipt',call(s,'contribute',30,2,10,102)==0)
 ck('one synchronized support outcome, no translation needed',s.call('commit',30,101,1,10,10,100)==0)
 q=s.save();ck('duplicate exact outcome no change',s.call('commit',30,101,1,10,10,100)==0 and s.save()==q)
 neg(s,'other outcome denied',lambda:s.call('commit',30,101,1,10,10,103))
 x=a.state();ck('complete checkpoint exact',x.load(q)==0 and x.save()==q)
 assert call(s,'release',30,1)==0
 neg(s,'new session blocked until both release',lambda:call(s,'invite',30,1,50000,10000,id=11,gen=2))
 assert call(s,'release',30,2)==0;s.advance(31)
 neg(s,'old grant cannot be reused',lambda:call(s,'invite',31,1,50000,10000,id=11))
 for ac,cap in [(1,90000),(2,50000)]:assert call(s,'invite',31,ac,cap,10000,id=11,gen=2)==0 and call(s,'consent',31,ac,1,id=11,gen=2)==0
 neg(s,'old baseline cannot be reused',lambda:call(s,'begin',31,1,10,0,100,id=11,gen=2))
 for ac in (1,2):assert call(s,'begin',31,ac,20,0,100,id=11,gen=2)==0
 q=s.save();ck('exact old release harmless',call(s,'release',30,1)==0 and s.save()==q)
 neg(s,'old release current tick denied',lambda:call(s,'release',31,1))
 neg(s,'stale grant denied on successor',lambda:call(s,'can_use',31,1,id=11))
 neg(s,'old receipt on new session denied',lambda:call(s,'contribute',31,1,20,101,id=11,gen=2))
 run(s,32,61,id=11,gen=2,b=20,f1=80000,f2=40000)
 ck('swapped capacity with feasible reposition capable',pr(s,11)==[30,30,30,30])
 assert call(s,'contribute',61,1,20,201,id=11,gen=2)==0 and call(s,'contribute',61,2,20,202,id=11,gen=2)==0
 ck('fresh successor outcome',s.call('commit',61,101,1,11,20,200)==0)
 ev['successive']={'prior':st(s),'current':st(s,11),'progress':pr(s,11)}
 for name,kw in [('wrong_geometry',{'geo':0}),('bench_held',{'bench':1}),('missing_contact',{'c1':0}),('unstable',{'stable':0}),('individual_cap_exceeded',{'f1':80000,'f2':40000}),('insufficient_total',{'f1':30000,'f2':50000})]:
  s=setup();init(s);run(s,1,40,**kw);ck(name+' no simultaneous valid sample',pr(s)==[0,0,0,30] and actor(s,1)[8]==actor(s,2)[8]==0)
  neg(s,name+' no contribution',lambda:call(s,'contribute',40,1,10,101));neg(s,name+' no outcome',lambda:s.call('commit',40,101,1,10,10,100))
  q=s.save();x=a.state();ck(name+' exact reopen',x.load(q)==0 and x.save()==q)
  ev[name]={'progress':pr(s),'status':st(s)}
 s=setup();init(s,caps=(90000,50000))
 run(s,1,40,f1=70000,f2=50000,geo=0)
 ck('same max total140N wrong geometry cannot qualify',pr(s)==[0,0,0,30])
 # Interruption after a receipt, followed by another 30 valid samples: old receipt is historical, not current.
 s=setup();init(s);run(s,1,30);assert call(s,'contribute',30,1,10,101)==0
 s.advance(31);assert sample(s,31,geo=0)==0
 ck('interrupted streak reset no erased history',pr(s)==[0,30,30,30] and actor(s,1)[8]==30 and actor(s,1)[10]==101)
 run(s,32,61)
 ck('fresh 30 valid, cumulative60',pr(s)==[30,30,60,30])
 neg(s,'old receipt cannot regain credit',lambda:call(s,'contribute',61,1,10,101))
 assert call(s,'contribute',61,2,10,102)==0
 neg(s,'historical receipt cannot combine with current receipt',lambda:s.call('commit',61,101,1,10,10,100))
 assert call(s,'contribute',61,1,10,103)==0
 ck('fresh receipt with current epoch sufficient',s.call('commit',61,101,1,10,10,100)==0)
 q=s.save();x=a.state();ck('history and epoch checkpoint exact',x.load(q)==0 and x.save()==q)
 s=setup();init(s);run(s,1,15)
 ck('withdrawal aborts and preserves 15 prior samples',call(s,'consent',15,2,0)==0 and pr(s)==[0,15,15,30] and st(s)[8]==1)
 s.advance(16);neg(s,'withdrawn actor no new synchronized sample',lambda:sample(s,16));neg(s,'remaining actor cannot resume synchronized',lambda:call(s,'can_use',16,1));neg(s,'no silent reconsent',lambda:call(s,'consent',16,2,1))
 ck('withdrawal historical actor force retained',actor(s,1)[8:10]==[15,600000] and actor(s,2)[8:10]==[15,1200000])
 q=s.save();x=a.state();ck('withdrawal exact reopen',x.load(q)==0 and x.save()==q);neg(s,'tampered checkpoint denied',lambda:s.load(q[:-1]+bytes([q[-1]^1])))
 ev['withdrawal']={'status':st(s),'progress':pr(s),'actors':[actor(s,1),actor(s,2)]}
 s=setup();init(s);run(s,1,20);s.advance(22)
 ck('skipped sample breaks consecutive streak',pr(s)==[0,20,20,30]);assert sample(s,22)==0
 ck('fresh new one count only',pr(s)==[1,20,21,30])
 s=setup();init(s,d=24*20);run(s,1,19);s.advance(20);neg(s,'deadline half open',lambda:sample(s,20));ck('deadline resets streak preserves history',pr(s)==[0,19,19,30])
 jwrite(o.out/'SYNC-TESTS.json',{'pass':sum(x['pass'] for x in tests),'fail':sum(not x['pass'] for x in tests),'tests':tests,'evidence':ev});print([x for x in tests if not x['pass']]);return int(any(not x['pass'] for x in tests))
if __name__=='__main__':raise SystemExit(main())
