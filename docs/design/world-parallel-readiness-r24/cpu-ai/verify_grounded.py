import ctypes as c,pathlib,argparse,random
from verify_frontier_r24 import jwrite,U,I,P,SZ
from verify_sync import Sync
H=pathlib.Path(__file__).resolve().parent
class Grounded(Sync):
 def __init__(self,lib):
  super().__init__(lib)
  specs=[('configure',[P,U,U,U,U,U,U,U],I),('config_status',[P,U,U,U,c.POINTER(U)],I),('sample_grounded',[P,U,U,U,U,U,U,U,U,U,U,U,I,I,U,U,U,I,I,I,I,I,I],I)]
  for n,args,ret in specs:
   f=getattr(self.a,'livs_r24_sync_'+n);f.argtypes=args;f.restype=ret;setattr(self,n,f)
def main():
 p=argparse.ArgumentParser();p.add_argument('--lib',type=pathlib.Path,default=H/'liblivs_route_r24.so');p.add_argument('--out',type=pathlib.Path,default=H);o=p.parse_args();a=Grounded(o.lib);tests=[];ev={}
 def ck(n,x):tests.append({'test':n,'pass':bool(x)})
 def setup(cap=(60000,100000),weight=140000,tol=100,required=30,configure=True):
  s=a.state();assert s.call('bind_clock',0,0)==0 and s.call('register',201,1)==0
  for who,cp in zip((1,2),cap):assert call(s,'invite',0,who,cp,100000)==0
  if configure:assert s.call('configure',0,201,1,10,weight,tol,required)==0
  for who in (1,2):assert call(s,'consent',0,who,1)==0
  for who in (1,2):assert call(s,'begin',0,who,100,0,100)==0
  return s
 def call(s,n,t,ac,*args,id=10,gen=1):
  return s.call(n,t,201,1,id,ac,1000*gen+ac,gen,*args)
 def sample(s,t,force=(49000,91000),ground=(1,1),transfer=(1,1),bench=0,geo=1,stable=1,contact=(1,1),legacy=False,id=10,gen=1,b=100,swap=False):
  actors=(1,1000*gen+1,gen,2,1000*gen+2,gen)
  if swap:actors=actors[3:]+actors[:3];force=force[::-1];ground=ground[::-1];transfer=transfer[::-1];contact=contact[::-1]
  args=(t,201,1,id,b,*actors,*contact,*force,bench,geo,stable)
  return s.call('sample',*args) if legacy else s.call('sample_grounded',*args,*ground,*transfer)
 def pr(s,id=10):return s.get('progress',4,201,1,id)
 def cfg(s,id=10):return s.get('config_status',4,201,1,id)
 def group(s,id=10):return s.get('status',12,201,1,id)
 def member(s,who,id=10):return s.get('actor_status',12,201,1,id,who)
 def neg(s,n,fn):
  b=s.save();ck(n,fn()<0 and s.save()==b)
 def run(s,first,last,**kw):
  for t in range(first,last+1):s.advance(t);assert sample(s,t,**kw)==0
 s=setup();ck('immutable actual object load config',cfg(s)==[1,140000,100,30])
 b=s.save();ck('duplicate exact config idempotent',s.call('configure',0,201,1,10,140000,100,30)==0 and s.save()==b)
 neg(s,'wrong weight immutable',lambda:s.call('configure',0,201,1,10,120000,100,30))
 neg(s,'wrong tolerance immutable',lambda:s.call('configure',0,201,1,10,140000,1000,30))
 neg(s,'wrong consecutive target immutable',lambda:s.call('configure',0,201,1,10,140000,100,1))
 s.advance(1);neg(s,'legacy sample bypass forbidden configured session',lambda:sample(s,1,legacy=True))
 ck('actual supported sample',sample(s,1)==0 and pr(s)==[1,1,1,30]);b=s.save()
 ck('atomic swapped actor order same grounded evidence byte-identical',sample(s,1,swap=True)==0 and s.save()==b)
 neg(s,'changed ground evidence same tick denied',lambda:sample(s,1,ground=(0,1)))
 run(s,2,29);neg(s,'29 not enough',lambda:call(s,'contribute',29,1,100,101))
 s.advance(30);assert sample(s,30)==0;ck('dynamic 140N 30 consecutive',pr(s)==[30,30,30,30] and member(s,1)[9]==1470000 and member(s,2)[9]==2730000)
 assert call(s,'contribute',30,1,100,101)==0
 neg(s,'one receipt not enough',lambda:s.call('commit',30,201,1,10,100,200))
 assert call(s,'contribute',30,2,100,102)==0;ck('one new shared outcome',s.call('commit',30,201,1,10,100,200)==0)
 b=s.save();q=a.state();ck('configured snapshot exact restore',q.load(b)==0 and q.save()==b)
 for n,kw in [('ungrounded_left',{'ground':(0,1)}),('ungrounded_right',{'ground':(1,0)}),('unknown_ground',{'ground':(2,1)}),('transfer_false',{'transfer':(0,1)}),('transfer_unknown',{'transfer':(1,2)}),('both_unknown',{'ground':(2,2),'transfer':(2,2)}),('bench_not_liv',{'bench':1}),('wrong_old_weight',{'force':(45000,75000)}),('individual_cap_exceeded',{'force':(61000,79000)}),('geometry_bad',{'geo':0}),('unstable',{'stable':0}),('contact_missing',{'contact':(1,0)})]:
  s=setup();run(s,1,31,**kw);ck(n+' no synchronous credit despite possible hand force',pr(s)==[0,0,0,30] and member(s,1)[8]==member(s,2)[8]==0)
  neg(s,n+' no receipt',lambda:call(s,'contribute',31,1,100,101));neg(s,n+' no outcome',lambda:s.call('commit',31,201,1,10,100,200))
  b=s.save();q=a.state();ck(n+' append-only unqualified exact restore',q.load(b)==0 and q.save()==b)
  ev[n]={'progress':pr(s),'group':group(s)}
 # Unknown evidence must reset current epoch and leave past receipts historical.
 s=setup();run(s,1,30);assert call(s,'contribute',30,1,100,101)==0
 s.advance(31);assert sample(s,31,transfer=(2,1))==0
 ck('unknown transfer resets streak preserves actual cumulative and receipt',pr(s)==[0,30,30,30] and member(s,1)[10]==101)
 run(s,32,61);assert call(s,'contribute',61,2,100,102)==0
 neg(s,'old receipt not enough in fresh epoch',lambda:s.call('commit',61,201,1,10,100,200))
 neg(s,'old receipt reuse forbidden',lambda:call(s,'contribute',61,1,100,101))
 assert call(s,'contribute',61,1,100,103)==0;ck('fresh two receipts after fresh ground evidence',s.call('commit',61,201,1,10,100,200)==0)
 b=s.save();q=a.state();ck('mixed known+unknown ledger exact restore',q.load(b)==0 and q.save()==b);neg(s,'tamper rejected',lambda:s.load(b[:-1]+bytes([b[-1]^1])))
 # Tolerance boundary and arbitrary object weights/required durations.
 for w,tol,f,expect in [(140000,100,(49000,90900),True),(140000,100,(49000,90899),False),(140000,100,(49000,91100),True),(140000,100,(49000,91101),False),(90000,0,(30000,60000),True),(90000,0,(30000,60001),False),(175000,500,(75000,100000),True)]:
  s=setup((100000,150000),w,tol,3);run(s,1,3,force=f);ck('dynamic force boundary '+str((w,tol,f)),(pr(s)[0]==3)==expect)
  if expect:
   assert call(s,'contribute',3,1,100,101)==0 and call(s,'contribute',3,2,100,102)==0;ck('dynamic required3 ticks commit '+str(w),s.call('commit',3,201,1,10,100,200)==0)
 s=setup(configure=False);s.advance(1);neg(s,'ground-aware sample cannot silently use legacy mode',lambda:sample(s,1));neg(s,'cannot switch config after actual begin',lambda:s.call('configure',1,201,1,10,140000,100,30))
 # A separate legacy test intentionally passes only old exact fixed load.
 ck('legacy default still isolated',cfg(s)==[0,120000,1000,30] and sample(s,1,force=(40000,80000),legacy=True)==0 and pr(s)==[1,1,1,30])
 jwrite(o.out/'GROUNDED-TESTS.json',{'pass':sum(x['pass'] for x in tests),'fail':sum(not x['pass'] for x in tests),'tests':tests,'evidence':ev});print([x for x in tests if not x['pass']]);return int(any(not x['pass'] for x in tests))
if __name__=='__main__':raise SystemExit(main())
