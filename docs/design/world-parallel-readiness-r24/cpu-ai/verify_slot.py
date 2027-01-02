import ctypes as c,pathlib,argparse,json
from verify_frontier_r24 import jwrite,sha,U,I,P,SZ
H=pathlib.Path(__file__).resolve().parent
class Req(c.Structure):_fields_=[(x,U) for x in ['actor','task','instance','slot','grant','lease','deadline_q','ready','request_id']]
class Res(c.Structure):_fields_=[('code',I),('token',U)]
class Slots:
 def __init__(self,lib):
  self.a=c.CDLL(str(lib));spec=[('create',[],P),('destroy',[P],None),('bind_clock',[P,U,U],I),('sync',[P,U],I),('clock_status',[P,c.POINTER(U)],I),('register',[P,U,U],I),('plan',[P,U,U,U,U,U,U,I,U],I),('alternative',[P,U,U,U,U,U,U,U,U],I),('resolve',[P,U,U,U,I],I),('plan_status',[P,U,c.POINTER(U)],I),('claim',[P,U,c.POINTER(Req),c.POINTER(Res)],I),('batch',[P,U,U,c.POINTER(Req),SZ,c.POINTER(Res)],I),('can_use',[P,U,U,U,U,U,U,U],I),('release',[P,U,U,U,U,U,U,U],I),('status',[P,U,U,c.POINTER(U)],I),('observe',[P,U,U,U,I,I,c.POINTER(U)],I),('save',[P,P,SZ],SZ),('load',[P,P,SZ],I)]
  for n,args,ret in spec:
   f=getattr(self.a,'livs_r24_slot_'+n);f.argtypes=args;f.restype=ret;setattr(self,n,f)
 def state(self):return State(self)
class State:
 def __init__(self,a):self.a=a;self.p=a.create()
 def __del__(self):
  if self.p:self.a.destroy(self.p);self.p=None
 def call(self,n,*args):return getattr(self.a,n)(self.p,*args)
 def save(self):
  n=self.call('save',None,0);buf=c.create_string_buffer(n);assert self.call('save',buf,n)==n;return buf.raw
 def load(self,b):return self.call('load',c.create_string_buffer(b),len(b))
 def get(self,n,k,*args):
  out=(U*k)();assert self.call(n,*args,out)==0;return list(out)
 def claim(self,t,r):
  out=Res();rc=self.call('claim',t,c.byref(r),c.byref(out));return rc,out.code,out.token
 def batch(self,t,id,rs):
  out=(Res*len(rs))();rc=self.call('batch',t,id,(Req*len(rs))(*rs),len(rs),out);return rc,[(x.code,x.token) for x in out]
 def advance(self,t):
  for j in range(self.get('clock_status',4)[1]+1,t+1):assert self.call('sync',j)==0
 def observe(self,a,i,vis,busy):return self.get('observe',2,a,i,1,vis,busy)
 def plan(self,a,task,i,g,lease=1,imp=0,d=1000):return self.call('plan',a,task,i,1,g,lease,imp,d)
 def alt(self,t,a,task,i,g,lease=1,d=1000):return self.call('alternative',t,a,task,i,1,g,lease,d)
 def release(self,t,a,task,i,g,lease=1):return self.call('release',t,a,task,i,1,g,lease)
def req(a,task,i,g,rid,lease=1,ready=1,d=1000):return Req(a,task,i,1,g,lease,d,ready,rid)
def setup(a,imp=0):
 s=a.state();assert s.call('bind_clock',0,0)==0 and s.call('register',101,1)==0 and s.call('register',102,1)==0
 assert s.plan(1,11,101,1001,imp=imp)==0 and s.plan(2,22,101,1002)==0;return s
def main():
 p=argparse.ArgumentParser();p.add_argument('--lib',type=pathlib.Path,default=H/'liblivs_route_r24.so');p.add_argument('--out',type=pathlib.Path,default=H);o=p.parse_args();a=Slots(o.lib);tests=[];ev={}
 def ck(n,x):tests.append({'test':n,'pass':bool(x)})
 s=setup(a);empty=setup(a);r1=req(1,11,101,1001,1);r2=req(2,22,101,1002,2)
 ck('hidden-other vs absent observation identical before cue',s.observe(2,101,0,0)==empty.observe(2,101,0,1)==[0,0])
 ck('explicit batch grants exactly one',s.batch(0,1,[r1,r2])==(0,[(0,1),(1,0)]))
 q=setup(a);ck('same explicit batch permuted exact result+state',q.batch(0,1,[r2,r1])==(0,[(1,0),(0,1)]) and q.save()==s.save())
 b=s.save();ck('batch duplicate permutation exact',s.batch(0,1,[r2,r1])==(0,[(1,0),(0,1)]) and s.save()==b)
 ck('partial batch/reused request id denied',s.batch(0,1,[r1])[0]!=0 and s.save()==b)
 ck('hidden busy no private leak after real hold',s.observe(2,101,0,1)==empty.observe(2,101,0,0)==[0,0])
 ck('actual visible cue distinguishes busy without identity',s.observe(2,101,1,1)==[1,1] and empty.observe(2,101,1,0)==[1,0])
 ck('cross actor release denied',s.release(0,2,11,101,1001)!=0 and s.save()==b)
 ck('same holder exact use',s.call('can_use',0,1,11,101,1,1001,1)==0)
 ck('different actor same slot use denied',s.call('can_use',0,2,22,101,1,1002,1)!=0)
 ck('routine alternative no prompt',s.alt(0,2,23,102,1003)==0 and s.get('plan_status',12,2)[9]==0)
 ck('distinct instances concurrent actual lease authority',s.claim(0,req(2,23,102,1003,3))==(0,0,2) and s.get('status',8,101,1)[0]==1 and s.get('status',8,102,1)[0]==2)
 ck('same Liv cannot claim second slot while held',s.claim(0,req(1,11,101,1001,4))[1]==1)
 b=s.save();q=a.state();ck('concurrent grants exact checkpoint reopen',q.load(b)==0 and q.save()==b)
 ck('wrong lease release no mutation',s.release(0,1,11,101,1001,2)!=0 and s.save()==b)
 ck('actor release independent second hold',s.release(0,1,11,101,1001)==0 and s.get('status',8,102,1)[0]==2)
 b=s.save();ck('old release exact duplicate idempotent',s.release(0,1,11,101,1001)==0 and s.save()==b)
 ck('released exact grant cannot reacquire',s.claim(0,req(1,11,101,1001,5))[1]!=0)
 # Fair next explicit batch: last winner1, new A grant, B alternative back to101.
 assert s.release(0,2,23,102,1003)==0;assert s.alt(0,1,12,101,1004,2)==0 and s.alt(0,2,24,101,1005,2)==0
 rr1=req(1,12,101,1004,6,2);rr2=req(2,24,101,1005,7,2)
 ck('fair next explicit batch rotates after last winner',s.batch(0,2,[rr1,rr2])==(0,[(1,0),(0,3)]))
 ck('stale release of former grant cannot clear new holder',s.release(0,1,11,101,1001)==0 and s.get('status',8,101,1)[0]==2)
 # Sequential arrival not reordered
 p1=setup(a);p2=setup(a);ck('sequential request order distinct from explicit batch',p1.claim(0,r2)[1]==0 and p1.claim(0,r1)[1]==1 and p2.claim(0,r1)[1]==0 and p2.claim(0,r2)[1]==1)
 # important alternative approved/refused/expired; Ren independent action through pending time
 for mode in ['approve','refuse','expire']:
  s=setup(a,1);old=s.get('plan_status',12,1)
  ck(mode+' important alternate prompts once',s.alt(0,1,12,102,1004,d=72)==1 and s.get('plan_status',12,1)[9]==1)
  b=s.save();ck(mode+' duplicate proposal state unchanged',s.alt(0,1,12,102,1004,d=72)==1 and s.save()==b)
  ck(mode+' Ren independent claim during Aya pending',s.claim(0,r2)[1]==0)
  s.advance(1);ck(mode+' real clock and Ren lease continue',s.get('clock_status',4)[2]==24 and s.call('can_use',1,2,22,101,1,1002,1)==0)
  if mode=='expire':
   s.advance(3);b=s.save();ck('late approval cannot alter original plan/physical claim',s.call('resolve',3,1,1,1)!=0 and s.get('plan_status',12,1)[:7]==old[:7] and s.save()==b)
  else:
   ck(mode+' wrong actor resolution denied',s.call('resolve',1,2,1,1)!=0)
   ck(mode+' exact consultation resolution',s.call('resolve',1,1,1,int(mode=='approve'))==0)
   p=s.get('plan_status',12,1);ck(mode+' original plan correct',p[0]==(12 if mode=='approve' else 11) and p[9]==1 and s.get('status',8,102,1)[0]==0)
   if mode=='approve':
    ck('approval alone not physical readiness',s.claim(1,req(1,12,102,1004,9,ready=0,d=72))[1]==1)
    ck('approved plan then actual readiness grants',s.claim(1,req(1,12,102,1004,10,d=72))[1]==0)
  ev[mode]={'plan':s.get('plan_status',12,1),'clock':s.get('clock_status',4),'slotA':s.get('status',8,101,1),'slotB':s.get('status',8,102,1)}
  q=a.state();b=s.save();ck(mode+' final exact reopen',q.load(b)==0 and q.save()==b)
 # same instance separate registered slots not blanket lock (different actors).
 s=a.state();assert s.call('bind_clock',0,0)==0 and s.call('register',101,1)==0 and s.call('register',101,2)==0
 assert s.plan(1,11,101,1001)==0 and s.call('plan',2,22,101,2,1002,1,0,1000)==0
 rr=req(2,22,101,1002,2);rr.slot=2
 ck('explicit distinct slots independent capacity not one-object-one-user',s.batch(0,1,[r1,rr])[1]==[(0,1),(0,2)])
 b=s.save();ck('clock jump and stale denied',s.call('sync',2)!=0 and s.save()==b)
 q=a.state();ck('tamper rejected',q.load(b[:-1]+bytes([b[-1]^1]))!=0)
 jwrite(o.out/'SLOT-TESTS.json',{'pass':sum(x['pass'] for x in tests),'fail':sum(not x['pass'] for x in tests),'tests':tests,'evidence':ev});print([(x['test'],x['pass']) for x in tests if not x['pass']]);return int(any(not x['pass'] for x in tests))
if __name__=='__main__':raise SystemExit(main())
