import ctypes as c,pathlib,argparse
from verify_frontier_r24 import jwrite,sha,U,I,P,SZ
from verify_slot import State
H=pathlib.Path(__file__).resolve().parent
L=c.c_int64
class Coop:
 def __init__(self,lib):
  self.a=c.CDLL(str(lib));base=[P,U,U,U,U];actor=base+[U,U,U]
  specs=[('create',[],P),('destroy',[P],None),('bind_clock',[P,U,U],I),('sync',[P,U],I),('clock_status',[P,c.POINTER(U)],I),('register',[P,U,U,U,U],I),('invite',actor+[U],I),('consent',actor+[I],I),('begin',actor+[U,L,L],I),('can_use',actor,I),('step',actor+[I,I],I),('contribute',actor+[U,U],I),('commit',base+[U,U,L,L],I),('release',actor,I),('status',[P,U,U,U,c.POINTER(U)],I),('actor_status',[P,U,U,U,U,c.POINTER(U)],I),('observe',[P,U,U,U,I,I,c.POINTER(U)],I),('save',[P,P,SZ],SZ),('load',[P,P,SZ],I)]
  for n,args,ret in specs:
   f=getattr(self.a,'livs_r24_coop_'+n);f.argtypes=args;f.restype=ret;setattr(self,n,f)
 def state(self):return State(self)
def main():
 p=argparse.ArgumentParser();p.add_argument('--lib',type=pathlib.Path,default=H/'liblivs_route_r24.so');p.add_argument('--out',type=pathlib.Path,default=H);o=p.parse_args();a=Coop(o.lib);tests=[];ev={}
 def ck(n,x):tests.append({'test':n,'pass':bool(x)})
 def setup():
  s=a.state();assert s.call('bind_clock',0,0)==0 and s.call('register',101,1,2,2)==0 and s.call('register',102,1,2,2)==0;return s
 def call(s,n,t,actor,*args,id=10,g=None,l=1,i=101):
  return s.call(n,t,i,1,id,actor,(1000+actor if g is None else g),l,*args)
 def status(s,id=10,i=101):return s.get('status',12,i,1,id)
 def act(s,actor,id=10,i=101):return s.get('actor_status',12,i,1,id,actor)
 def neg(s,n,fn):
  before=s.save();rc=fn();ck(n,rc<0 and s.save()==before)
 def init(s,id=10,l=1,g1=1001,g2=1002,b=10,x=0,z=0,t=0,d=10000):
  for ac,g in [(1,g1),(2,g2)]:assert call(s,'invite',t,ac,d,id=id,g=g,l=l)==0
  for ac,g in [(1,g1),(2,g2)]:assert call(s,'consent',t,ac,1,id=id,g=g,l=l)==0
  for ac,g in [(1,g1),(2,g2)]:assert call(s,'begin',t,ac,b,x,z,id=id,g=g,l=l)==0
 s=setup();blank=setup()
 ck('hidden state identical absent',s.get('observe',2,1,101,1,0,1)==blank.get('observe',2,1,101,1,0,0)==[0,0])
 neg(s,'policy redefinition denied',lambda:s.call('register',101,1,3,2))
 ck('invite one',call(s,'invite',0,1,10000)==0)
 neg(s,'begin before second consent denied',lambda:call(s,'begin',0,1,10,0,0))
 ck('invite two',call(s,'invite',0,2,10000)==0)
 neg(s,'capacity third denied',lambda:call(s,'invite',0,3,10000))
 neg(s,'other session conflicts same slot',lambda:call(s,'invite',0,3,10000,id=11))
 neg(s,'actor pending elsewhere denied',lambda:call(s,'invite',0,1,10000,id=11,g=2001,i=102))
 ck('first consent own actor',call(s,'consent',0,1,1)==0)
 neg(s,'wrong actor grant cannot consent',lambda:call(s,'consent',0,2,1,g=1001))
 neg(s,'one consent not enough',lambda:call(s,'begin',0,1,10,0,0))
 ck('second consent own actor',call(s,'consent',0,2,1)==0)
 ck('first durable baseline established',call(s,'begin',0,1,10,0,0)==0)
 neg(s,'mismatch pose denied',lambda:call(s,'begin',0,2,10,1,0))
 neg(s,'mismatch baseline denied',lambda:call(s,'begin',0,2,11,0,0))
 neg(s,'physical use before all begin denied',lambda:call(s,'can_use',0,1))
 ck('same baseline second begins',call(s,'begin',0,2,10,0,0)==0)
 ck('all ready exact grants',call(s,'can_use',0,1)==call(s,'can_use',0,2)==0)
 neg(s,'no credit at begin tick',lambda:call(s,'step',0,1,1,1))
 s.advance(1)
 ck('actual positive contact drive actor1',call(s,'step',1,1,1,1)==0 and act(s,1)[7]==1)
 ck('actor2 contact no drive not credit',call(s,'step',1,2,1,0)==0 and act(s,2)[7]==0)
 old=s.save();ck('duplicate step exact',call(s,'step',1,1,1,1)==0 and s.save()==old)
 neg(s,'conflicting same tick step denied',lambda:call(s,'step',1,1,1,0))
 neg(s,'actor2 no drive receipt denied',lambda:call(s,'contribute',1,2,10,102))
 ck('actor1 contribution distinct',call(s,'contribute',1,1,10,101)==0)
 neg(s,'single receipt cannot commit shared outcome',lambda:s.call('commit',1,101,1,10,10,100,500,0))
 s.advance(2);ck('actor2 independent new qualified step',call(s,'step',2,2,1,1)==0)
 neg(s,'prior actor receipt cannot reuse',lambda:call(s,'contribute',2,2,10,101))
 neg(s,'shared baseline cannot become receipt',lambda:call(s,'contribute',2,2,10,10))
 ck('actor2 own receipt',call(s,'contribute',2,2,10,102)==0)
 neg(s,'both receipts but no actual object delta',lambda:s.call('commit',2,101,1,10,10,100,99,0))
 neg(s,'outcome cannot reuse contributor receipt',lambda:s.call('commit',2,101,1,10,10,101,101,0))
 ck('exact one shared outcome at threshold',s.call('commit',2,101,1,10,10,100,100,0)==0)
 old=s.save();ck('duplicate outcome exact',s.call('commit',2,101,1,10,10,100,100,0)==0 and s.save()==old)
 neg(s,'second outcome denied',lambda:s.call('commit',2,101,1,10,10,103,101,0))
 neg(s,'post outcome use denied',lambda:call(s,'can_use',2,1))
 q=a.state();ck('shared outcome roundtrip',q.load(old)==0 and q.save()==old)
 ck('first actor release',call(s,'release',2,1)==0)
 neg(s,'successor denied until both released',lambda:call(s,'invite',2,1,10000,id=11,g=2001,l=2))
 ck('both released outcome retained',call(s,'release',2,2)==0 and status(s)[9]==100)
 s.advance(3)
 neg(s,'old grant reuse denied',lambda:call(s,'invite',3,1,10000,id=11))
 for ac,g in [(1,2001),(2,2002)]:assert call(s,'invite',3,ac,10000,id=11,g=g,l=2)==0 and call(s,'consent',3,ac,1,id=11,g=g,l=2)==0
 neg(s,'old baseline reuse denied successor',lambda:call(s,'begin',3,1,10,100,0,id=11,g=2001,l=2))
 for ac,g in [(1,2001),(2,2002)]:assert call(s,'begin',3,ac,20,100,0,id=11,g=g,l=2)==0
 old=s.save();ck('exact old release replay no effect',call(s,'release',2,1)==0 and s.save()==old)
 neg(s,'wrong stale release at current tick',lambda:call(s,'release',3,1))
 neg(s,'old grant cannot release successor',lambda:call(s,'release',3,1,id=11))
 neg(s,'old baseline cannot contribute successor',lambda:call(s,'contribute',3,1,10,201,id=11,g=2001,l=2))
 neg(s,'no post handoff credit',lambda:call(s,'contribute',3,1,20,201,id=11,g=2001,l=2))
 s.advance(4)
 for ac,g in [(1,2001),(2,2002)]:assert call(s,'step',4,ac,1,1,id=11,g=g,l=2)==0
 neg(s,'old receipt globally cannot be replayed',lambda:call(s,'contribute',4,1,20,101,id=11,g=2001,l=2))
 for ac,g,r in [(1,2001,201),(2,2002,202)]:assert call(s,'contribute',4,ac,20,r,id=11,g=g,l=2)==0
 neg(s,'prior displacement from original pose not new move',lambda:s.call('commit',4,101,1,11,20,200,100,0))
 ck('fresh posthandoff delta outcome',s.call('commit',4,101,1,11,20,200,200,0)==0)
 ev['successive']={'first':status(s),'second':status(s,11),'actor1':act(s,1,11),'actor2':act(s,2,11)}
 # Refusal or mid-use revocation, deadline, no-drive/no-contact controls.
 for mode in ['refuse','revoke','expiry','nodrive','nocontact','release']:
  s=setup()
  if mode=='refuse':
   assert call(s,'invite',0,1,10000)==0 and call(s,'invite',0,2,10000)==0 and call(s,'consent',0,1,1)==0
   ck('refusal aborts',call(s,'consent',0,2,0)==0 and status(s)[10]==1)
   neg(s,'refused participant no silent reconsent',lambda:call(s,'consent',0,2,1))
   neg(s,'refused participant no physical begin',lambda:call(s,'begin',0,1,10,0,0))
  else:
   init(s,d=(24 if mode=='expiry' else 10000));s.advance(1)
   if mode=='revoke':
    ck('mid-session revoke aborts all',call(s,'consent',1,2,0)==0 and status(s)[10]==1)
    neg(s,'partner cannot proceed after revoke',lambda:call(s,'step',1,1,1,1))
   elif mode=='release':
    ck('release before outcome aborts',call(s,'release',1,2)==0 and status(s)[10]==1)
    neg(s,'remaining partner cannot proceed',lambda:call(s,'step',1,1,1,1))
   elif mode=='expiry':
    neg(s,'half-open deadline no post expiry credit',lambda:call(s,'step',1,1,1,1))
    neg(s,'expired session cannot proceed',lambda:call(s,'can_use',1,2))
   else:
    for ac in [1,2]:assert call(s,'step',1,ac,int(mode!='nocontact'),int(mode!='nodrive'))==0
    neg(s,mode+' no participant receipt',lambda:call(s,'contribute',1,1,10,101))
    neg(s,mode+' no shared outcome despite pose delta',lambda:s.call('commit',1,101,1,10,10,100,1000,0))
  b=s.save();q=a.state();ck(mode+' exact checkpoint',q.load(b)==0 and q.save()==b);ev[mode]=status(s)
  neg(s,mode+' tamper load denial',lambda:s.load(b[:-1]+bytes([b[-1]^1])))
 # disjoint cooperative sessions, distinct explicit registered slots.
 s=setup();assert s.call('register',101,2,2,2)==0
 init(s)
 for ac in [3,4]:
  assert s.call('invite',0,101,2,12,ac,1000+ac,1,10000)==0
  assert s.call('consent',0,101,2,12,ac,1000+ac,1,1)==0
 for ac in [3,4]:assert s.call('begin',0,101,2,12,ac,1000+ac,1,30,0,0)==0
 ck('explicit separate slots can hold independently',s.call('can_use',0,101,1,10,1,1001,1)==0 and s.call('can_use',0,101,2,12,3,1003,1)==0)
 ck('hidden busy vs no busy identical',s.get('observe',2,4,101,1,0,1)==s.get('observe',2,4,101,1,0,0)==[0,0])
 ck('visible observed busy no identity',s.get('observe',2,4,101,1,1,1)==[1,1])
 jwrite(o.out/'COOP-TESTS.json',{'pass':sum(x['pass'] for x in tests),'fail':sum(not x['pass'] for x in tests),'tests':tests,'evidence':ev})
 print([(x['test'],x['pass']) for x in tests if not x['pass']]);return int(any(not x['pass'] for x in tests))
if __name__=='__main__':raise SystemExit(main())
