import ctypes as c,pathlib,argparse
from verify_frontier_r24 import jwrite,U,I,P,SZ
from verify_slot import State
H=pathlib.Path(__file__).resolve().parent;L=c.c_int64
class Carry:
 def __init__(self,lib):
  self.a=c.CDLL(str(lib));base=[P,U,U,U];actor=base+[U,U,U]
  specs=[('create',[],P),('destroy',[P],None),('bind_clock',[P,U,U],I),('sync',[P,U],I),('clock_status',[P,c.POINTER(U)],I),('configure',base+[U,U,U,L,L,L,L,U],I),('invite',actor+[U,U],I),('consent',actor+[I],I),('begin',actor+[U,L,L],I),('plan',base+[U,U,I,L,L],I),('can_support',actor,I),('can_use',actor+[U],I),('sample',base+[U,U,U,U,U,U,U,U,I,I,U,U,U,I,I,I,I,I,I,I,I,L,L],I),('contribute',actor+[U,U],I),('commit',base+[U,U],I),('release',actor,I),('status',[P,U,U,c.POINTER(U)],I),('actor_status',[P,U,U,U,c.POINTER(U)],I),('pose_status',[P,U,U,c.POINTER(L)],I),('plan_status',[P,U,U,c.POINTER(U)],I),('config_status',[P,U,U,c.POINTER(U)],I),('save',[P,P,SZ],SZ),('load',[P,P,SZ],I)]
  for n,args,ret in specs:
   f=getattr(self.a,'livs_r24_carry_'+n);f.argtypes=args;f.restype=ret;setattr(self,n,f)
 def state(self):return State(self)
def main():
 p=argparse.ArgumentParser();p.add_argument('--lib',type=pathlib.Path,default=H/'liblivs_route_r24.so');p.add_argument('--out',type=pathlib.Path,default=H);o=p.parse_args();a=Carry(o.lib);tests=[];ev={}
 def ck(n,x):tests.append({'test':n,'pass':bool(x)})
 def new():
  s=a.state();assert s.call('bind_clock',0,0)==0;return s
 def cfg(s,t=0,id=10,start=(0,0),goal=(400,0),tol=10,required=30):return s.call('configure',t,201,id,140000,100,required,*start,*goal,tol)
 def call(s,n,t,ac,*args,id=10,gen=1):return s.call(n,t,201,id,ac,1000*gen+ac,gen,*args)
 def setup(s,t=0,id=10,gen=1,base=100,start=(0,0),goal=(400,0),status=0,required=30):
  assert cfg(s,t,id,start,goal,10,required)==0
  for ac,cp in [(1,60000),(2,100000)]:assert call(s,'invite',t,ac,cp,1000000,id=id,gen=gen)==0
  for ac in (1,2):assert call(s,'consent',t,ac,1,id=id,gen=gen)==0
  for ac in (1,2):assert call(s,'begin',t,ac,base,*start,id=id,gen=gen)==0
  assert plan(s,t,1,status,goal,id=id,b=base)==0
 def plan(s,t,rev,status,target=(400,0),id=10,b=100):return s.call('plan',t,201,id,b,rev,status,*target)
 def sample(s,t,pose=(0,0),settled=0,rev=1,force=(49000,91000),ground=(1,1),transfer=(1,1),contact=(1,1),sweep=1,geo=1,stable=1,bench=0,id=10,gen=1,b=100,swap=False):
  actors=(1,1000*gen+1,gen,2,1000*gen+2,gen)
  if swap:actors=actors[3:]+actors[:3];force=force[::-1];ground=ground[::-1];transfer=transfer[::-1];contact=contact[::-1]
  return s.call('sample',t,201,id,b,rev,*actors,*contact,*force,bench,geo,stable,*ground,*transfer,sweep,settled,*pose)
 def st(s,id=10):return s.get('status',16,201,id)
 def ps(s,id=10):return s.get('plan_status',5,201,id)
 def mem(s,ac,id=10):return s.get('actor_status',12,201,id,ac)
 def pos(s,id=10):
  out=(L*6)();assert s.call('pose_status',201,id,out)==0;return list(out)
 def neg(s,n,fn):
  b=s.save();ck(n,fn()<0 and s.save()==b)
 def run(s,start,last,**kw):
  for t in range(start,last+1):s.advance(t);assert sample(s,t,**kw)==0
 s=new();neg(s,'goal cannot be same as start/tolerance',lambda:cfg(s,goal=(5,0)))
 assert cfg(s)==0
 neg(s,'immutable goal cannot change',lambda:cfg(s,goal=(450,0)))
 neg(s,'plan before both consent and begin denied',lambda:plan(s,0,1,0))
 for ac,cp in [(1,60000),(2,100000)]:assert call(s,'invite',0,ac,cp,1000000)==0
 assert call(s,'consent',0,1,1)==0
 neg(s,'one consent cannot begin',lambda:call(s,'begin',0,1,100,0,0))
 assert call(s,'consent',0,2,1)==0
 neg(s,'wrong actual measured baseline pose rejected',lambda:call(s,'begin',0,1,100,1,0))
 assert call(s,'begin',0,1,100,0,0)==0
 neg(s,'both begin required',lambda:call(s,'can_support',0,1))
 assert call(s,'begin',0,2,100,0,0)==0
 ck('support authorized before route but horizontal not',call(s,'can_support',0,1)==0 and call(s,'can_use',0,1,1)<0)
 assert plan(s,0,1,0)==0;ck('route current clear authorizes motion',call(s,'can_use',0,1,1)==0)
 neg(s,'skipped route revision denied',lambda:plan(s,0,3,0))
 neg(s,'conflicting same revision denied',lambda:plan(s,0,1,1))
 neg(s,'no sample prephysical same tick',lambda:sample(s,0))
 run(s,1,35,pose=(0,0),settled=1);ck('static hold cannot count carry settle at start',st(s)[10:14]==[35,0,0,0])
 neg(s,'static hold no receipt',lambda:call(s,'contribute',35,1,100,101))
 for t in range(36,46):s.advance(t);assert sample(s,t,pose=((t-35)*40,0))==0
 ck('actual qualified moving counts separately',st(s)[10:14]==[45,10,0,0] and pos(s)==[0,0,400,0,400,0])
 run(s,46,74,pose=(400,0),settled=1)
 neg(s,'29 consecutive settle insufficient',lambda:call(s,'contribute',74,1,100,101))
 s.advance(75);assert sample(s,75,pose=(400,0),settled=1)==0
 ck('actual destination 30 consecutive',st(s)[12:14]==[30,30])
 b=s.save();ck('same sample actor permutation idempotent',sample(s,75,pose=(400,0),settled=1,swap=True)==0 and s.save()==b)
 neg(s,'changed actual pose same tick denied',lambda:sample(s,75,pose=(401,0),settled=1))
 assert call(s,'contribute',75,1,100,101)==0
 neg(s,'single own receipt not all',lambda:s.call('commit',75,201,10,100,200))
 assert call(s,'contribute',75,2,100,102)==0;ck('one shared carry completion',s.call('commit',75,201,10,100,200)==0)
 b=s.save();q=a.state();ck('complete exact restore',q.load(b)==0 and q.save()==b);neg(s,'tamper rejected',lambda:s.load(b[:-1]+bytes([b[-1]^1])))
 ev['completed']={'status':st(s),'pose':pos(s),'members':[mem(s,1),mem(s,2)]}
 # Replan observed blocked/unknown preserves support but invalidates prior route/settlement.
 s=new();setup(s)
 for t in range(1,6):s.advance(t);assert sample(s,t,pose=(t*20,0))==0
 assert plan(s,5,2,1,(200,0))==0;ck('blocked retains support denies move',call(s,'can_support',5,1)==0 and call(s,'can_use',5,1,2)<0 and st(s)[10:14]==[5,5,0,0])
 neg(s,'stale old clear revision denies move',lambda:call(s,'can_use',5,1,1))
 s.advance(6);neg(s,'stale revision sample denied',lambda:sample(s,6,pose=(100,0),rev=1))
 assert sample(s,6,pose=(110,0),rev=2,sweep=0)==0;ck('actual unqualified displacement recorded without credit',st(s)[10:12]==[5,5] and pos(s)[2:4]==[110,0])
 assert plan(s,6,3,2,(250,0))==0;ck('unknown route denied, support remains',call(s,'can_support',6,2)==0 and call(s,'can_use',6,2,3)<0)
 s.advance(7);assert sample(s,7,pose=(110,0),rev=3)==0
 assert plan(s,7,4,0,(400,0))==0;ck('fresh observed route authorizes',call(s,'can_use',7,1,4)==0)
 run(s,8,12,pose=(150,0),rev=4);s.advance(13);assert sample(s,13,pose=(400,0),rev=4)==0
 run(s,14,43,pose=(400,0),settled=1,rev=4)
 ck('new route actual displacement and settle, old totals preserved',st(s)[10:14]==[41,7,30,30])
 assert call(s,'contribute',43,1,100,101)==0
 # Replan at endpoint invalidates pending receipt and requires fresh movement on current revision.
 assert plan(s,43,5,0,(400,0))==0
 run(s,44,73,pose=(400,0),settled=1,rev=5)
 ck('new route at endpoint without fresh motion cannot borrow prior travel',st(s)[12]==0 and st(s)[11]==7)
 neg(s,'stale receipt not accepted after replan',lambda:call(s,'contribute',73,1,100,101))
 neg(s,'new receipt no fresh movement denied',lambda:call(s,'contribute',73,2,100,102))
 s.advance(74);assert sample(s,74,pose=(395,0),rev=5)==0
 run(s,75,104,pose=(400,0),settled=1,rev=5)
 assert call(s,'contribute',104,1,100,103)==0 and call(s,'contribute',104,2,100,104)==0;ck('new revision only after new actual movement',s.call('commit',104,201,10,100,200)==0)
 b=s.save();q=a.state();ck('multi revision history exact reopen',q.load(b)==0 and q.save()==b)
 ev['replan']={'status':st(s),'pose':pos(s),'plan':ps(s)}
 # Unqualified movement into goal cannot borrow earlier qualified movement in same revision.
 s=new();setup(s);s.advance(1);assert sample(s,1,pose=(100,0))==0;s.advance(2);assert sample(s,2,pose=(400,0),ground=(2,1))==0
 run(s,3,32,pose=(400,0),settled=1)
 ck('unqualified motion invalidates previous pending motion proof',st(s)[12]==0 and st(s)[11]==1 and pos(s)[2]==400)
 neg(s,'physically at goal but unqualified travel cannot contribute',lambda:call(s,'contribute',32,1,100,101))
 # Physical consent withdrawal retains prior historic movement but stops both permissions.
 s=new();setup(s);s.advance(1);assert sample(s,1,pose=(100,0))==0
 assert call(s,'consent',1,2,0)==0
 ck('withdraw abort no movement/support permissions, prior counted',st(s)[7]==1 and st(s)[11]==1 and call(s,'can_support',1,1)<0 and call(s,'can_use',1,1,1)<0)
 s.advance(2);neg(s,'new sample after withdrawal denied',lambda:sample(s,2,pose=(200,0)))
 neg(s,'no silent reconsent',lambda:call(s,'consent',2,2,1))
 # Negative same geometry and weight, each actual evidence condition.
 for name,kw in [('ground_unknown',{'ground':(2,1)}),('transfer_bad',{'transfer':(0,1)}),('contact_unknown',{'contact':(1,2)}),('bench',{'bench':1}),('sweep_unknown',{'sweep':2}),('sweep_collision',{'sweep':0}),('weak_actual_force',{'force':(49000,80000)}),('wrong_geometry',{'geo':0}),('unstable',{'stable':0})]:
  q=new();setup(q);run(q,1,35,pose=(400,0),settled=1,**kw);ck(name+' no actual qualifying movement/settle',st(q)[10:14]==[0,0,0,0]);neg(q,name+' no receipt',lambda:call(q,'contribute',35,1,100,101));z=a.state();b=q.save();ck(name+' invalid physics history exact reopen',z.load(b)==0 and z.save()==b)
 # Fresh session must use real start, old IDs cannot credit.
 s=new();setup(s);s.advance(1);assert sample(s,1,pose=(100,0))==0
 assert call(s,'release',1,1)==0
 neg(s,'successor denied pending partner release',lambda:cfg(s,1,11,start=(100,0),goal=(500,0)))
 assert call(s,'release',1,2)==0;s.advance(2);setup(s,2,11,2,200,(100,0),(500,0),required=3)
 neg(s,'old grant no successor capability',lambda:call(s,'can_use',2,1,1,id=11))
 b=s.save();ck('exact old release replay no successor mutation',call(s,'release',1,1)==0 and s.save()==b)
 s.advance(3);assert sample(s,3,pose=(500,0),id=11,gen=2,b=200)==0
 run(s,4,6,pose=(500,0),settled=1,id=11,gen=2,b=200)
 assert call(s,'contribute',6,1,200,201,id=11,gen=2)==0 and call(s,'contribute',6,2,200,202,id=11,gen=2)==0;ck('successor actual start goal and new outcome',s.call('commit',6,201,11,200,300)==0 and pos(s,11)==[100,0,500,0,500,0])
 b=s.save();q=a.state();ck('old and new session history exact reopen',q.load(b)==0 and q.save()==b)
 jwrite(o.out/'CARRY-TESTS.json',{'pass':sum(x['pass'] for x in tests),'fail':sum(not x['pass'] for x in tests),'tests':tests,'evidence':ev});print([x for x in tests if not x['pass']]);return int(any(not x['pass'] for x in tests))
if __name__=='__main__':raise SystemExit(main())
