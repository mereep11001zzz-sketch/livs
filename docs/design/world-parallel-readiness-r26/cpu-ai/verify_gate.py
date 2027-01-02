import ctypes as C,argparse,pathlib,json,random
H=pathlib.Path(__file__).resolve().parent
U=C.c_uint64;I=C.c_int64;N=C.c_int;P=C.c_void_p
AU=C.POINTER(U);AI=C.POINTER(I);AN=C.POINTER(N)
API={'configure':[U]*18,'observe':[U]*5+[N]*9,'can_lift':[U]*7,'can_move':[U]*8,'can_protect':[U]*7+[N],'sample':[U]*5+[N]+[AU]*6+[AI,AN]+[N]*3+[AU,AU,U,AN,U],'status':[U,U,AU],'save':[P,C.c_size_t],'load':[P,C.c_size_t]}
class Gate:
 def __init__(self,p):
  self.lib=C.CDLL(str(p.resolve()));self.f={}
  for k,args in API.items():
   f=getattr(self.lib,'livs_r26_gate_'+k);f.argtypes=[P]+args;f.restype=C.c_size_t if k=='save' else N;self.f[k]=f
  for k,args,r in [('create',[],P),('destroy',[P],None)]:
   f=getattr(self.lib,'livs_r26_gate_'+k);f.argtypes=args;f.restype=r;self.f[k]=f
 def state(self):return State(self)
class State:
 def __init__(self,a):self.a=a;self.p=a.f['create']()
 def __del__(self):
  if self.p:self.a.f['destroy'](self.p)
 def call(self,n,*args):return self.a.f[n](self.p,*args)
 def save(self):
  n=self.call('save',None,0);b=C.create_string_buffer(n);assert self.call('save',b,n)==n;return bytes(b)
 def load(self,b):return self.call('load',b,len(b))
 def status(self,o=203,s=10):
  b=(U*24)();assert self.call('status',o,s,b)==0;return list(b)
 def sample(self,t,o,s,b,rev,mode=0,n=(0,0),sp=(0,0),imp=(816667,1516667),comp=(4900,9100),pk=(49000,91000),bi=(0,0),cl=(0,0),end=(1,1),ready=1,lower=0,r25=0,bn=(0,0),bs=(0,0),bp=0,be=(0,0),bend=0):
  return self.call('sample',t,o,s,b,rev,mode,*[(U*2)(*x) for x in (n,sp,imp,comp,pk,bi)],(I*2)(*cl),(N*2)(*end),ready,lower,r25,(U*2)(*bn),(U*2)(*bs),bp,(N*2)(*be),bend)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--lib',type=pathlib.Path,default=H/'liblivs_gate_r26.so');ap.add_argument('--out',type=pathlib.Path,default=H);a=ap.parse_args();g=Gate(a.lib);tests=[];ids=(203,10,100);a1=(1,101,8);a2=(2,102,8)
 def ck(name,x):tests.append({'test':name,'pass':bool(x)})
 def make(required=3):
  s=g.state();assert s.call('configure',*ids,*a1,*a2,140000,150000,150000,25000,60000,100000,required,175000,150000)==0;return s
 def obs(s,t,rev=1,route=0,c=(1,1),h=(1,1),gr=(1,1),pred=1,r25=0):return s.call('observe',t,*ids,rev,route,*c,*h,*gr,pred,r25)
 def lift(s,t,a=a1):return s.call('can_lift',t,*ids,*a)
 def move(s,t,rev=1,a=a1):return s.call('can_move',t,*ids,rev,*a)
 def prot(s,t,m=2,a=a1):return s.call('can_protect',t,*ids,*a,m)
 def sample(s,t,rev=1,**k):return s.sample(t,*ids,rev,**k)
 def empty(s,t,rev=1,**k):return sample(s,t,rev,imp=(0,0),comp=(0,0),pk=(0,0),end=(0,0),ready=0,**k)
 q=make();ck('initial no observation',lift(q,0)<0)
 ck('unknown current geometry denies both load and active',obs(q,0,h=(2,1))==0 and lift(q,0)<0 and move(q,0)<0 and empty(q,0)==0)
 ck('actual current contacts allow bounded initial load but no move',obs(q,1)==0 and lift(q,1)==0 and move(q,1)<0 and sample(q,1,n=(1,1),sp=(100000,90000),ready=0)==0 and q.status()[10:16]==[1,1,1,1,1,1])
 ck('first actual transfer ticks count',obs(q,2)==0 and sample(q,2)==0 and q.status()[7]==1)
 ck('second actual transfer ticks count',obs(q,3)==0 and sample(q,3)==0 and q.status()[7]==2)
 ck('not yet ready movement',obs(q,4)==0 and move(q,4)<0 and sample(q,4)==0 and q.status()[5]==3 and q.status()[7]==3)
 ck('both fresh actors readiness',obs(q,5)==0 and move(q,5)==move(q,5,a=a2)==0 and move(q,5,a=(1,101,9))<0)
 ck('first actual qualified mode1',sample(q,5,mode=1,r25=1)==0 and q.status()[5]==4 and q.status()[8]==1)
 b=q.save();ck('duplicate exact sample no double count',sample(q,5,mode=1,r25=1)==0 and q.save()==b)
 ck('conflicting same-tick sample no mutation',sample(q,5,mode=1,r25=1,imp=(816668,1516667))<0 and q.save()==b)
 ck('contact loss observed actual ends, no drive credit',obs(q,6,r25=1)==0 and sample(q,6,mode=1,imp=(800000,0),pk=(49000,0),comp=(4900,0),end=(1,0),ready=0,r25=1)==-6 and q.status()[8]==1 and q.status()[7]==0)
 ck('old contact epoch cannot move after one-hand loss',obs(q,7,r25=1)==0 and move(q,7)<0 and sample(q,7,n=(0,1),sp=(0,100000),r25=1)==0 and q.status()[10:14]==[1,2,1,2])
 ck('recontact restarts contiguous evidence',q.status()[7]==1)
 ck('other hand within-tick bounce also resets freshness',obs(q,8,r25=1)==0 and sample(q,8,n=(2,0),sp=(90000,0),r25=1)==0 and q.status()[7]==1 and q.status()[10:14]==[3,2,3,2])
 for t in (9,10):assert obs(q,t,r25=1)==sample(q,t,r25=1)==0
 ck('restored exact support streak',obs(q,11,r25=1)==0 and move(q,11)==0 and sample(q,11,mode=1,r25=1)==0 and q.status()[8]==2)
 ck('new unknown rev distinct protective permission',obs(q,12,2,2,r25=2)==0 and move(q,12,2)<0 and prot(q,12)==0 and prot(q,12,3,a2)==0 and sample(q,12,2,mode=2,r25=2)==0 and q.status()[5]==5)
 ck('bench onset actual limit and transfer no carry credit',obs(q,13,2,2,r25=3)==0 and sample(q,13,2,mode=3,r25=3,bn=(1,1),bs=(90000,100000),bp=142000,bi=(1000000,1000000),be=(1,1),bend=140000)==0 and q.status()[8]==2)
 ck('actual lower support endpoint clears old hand readiness',obs(q,14,2,2,r25=3)==0 and empty(q,14,2,mode=3,r25=4,lower=1,bp=140000,bi=(1000000,1333333),be=(1,1),bend=140000)==0 and q.status()[5]==6)
 b=q.save();r=g.state();ck('saved bench/static stage exact reopen',r.load(b)==0 and r.save()==b);q=r
 ck('same revision cannot relift',obs(q,15,2,2,r25=4)==0 and lift(q,15)<0 and empty(q,15,2,r25=4,lower=1,bp=140000,bi=(1000000,1333333),be=(1,1),bend=140000)==0)
 ck('fresh known observation permits relift but no old contact credit',obs(q,16,3,r25=4)==0 and lift(q,16)==0 and move(q,16,3)<0 and sample(q,16,3,n=(1,1),sp=(90000,95000),ready=0,r25=4,bp=130000,be=(1,1),bend=120000)==0)
 for t in (17,18,19):assert obs(q,t,3,r25=4)==sample(q,t,3,r25=4)==0
 ck('fresh actual contact and transfer enable one resumed mode1',obs(q,20,3,r25=4)==0 and move(q,20,3)==0 and sample(q,20,3,mode=1,r25=1)==0 and q.status()[18]==1 and q.status()[8]==3)
 ck('stale lease or revision cannot authorize',move(q,20,2)<0 and move(q,20,3,a=(1,101,9))<0)
 q=make();obs(q,0);sample(q,0,n=(1,1));obs(q,1,2,2,r25=3)
 ck('bench-settled flag without actual load transfer latches failure',empty(q,1,2,mode=3,r25=4,lower=1)==-5 and q.status()[5]==7)
 q=make();obs(q,0);sample(q,0,n=(1,1),imp=(1000,1000))
 ck('positive but insufficient impulse cannot grant transfer',q.status()[7]==0 and obs(q,1)==0 and move(q,1)<0)
 q=make();obs(q,0);sample(q,0,n=(1,1),bi=(100000,100000))
 ck('nonzero bench load prevents full suspended readiness',q.status()[7]==0)
 q=make();obs(q,0);sample(q,0,n=(1,1));obs(q,1,2,2,r25=3);assert empty(q,1,2,mode=3,r25=4,lower=1,bp=140000,bi=(1000000,1333333),be=(1,1),bend=140000)==0
 obs(q,2,3,r25=4)
 ck('fresh onset while bench still loaded retained, not stale settled reset',sample(q,2,3,n=(1,1),sp=(50000,50000),ready=0,r25=4,lower=1,bp=140000,bi=(1000000,1333333),be=(1,1),bend=140000)==0 and q.status()[5]==2)
 for t in (3,4,5):assert obs(q,t,3,r25=4)==sample(q,t,3,r25=4)==0
 ck('fresh genuine onset then unloaded transfer can permit movement',obs(q,6,3,r25=4)==0 and move(q,6,3)==0)
 # Independent unsafe onset controls
 for label,kwargs in [('speed',{'sp':(150001,0)}),('close',{'cl':(150001,0)}),('compression',{'comp':(25001,9100)}),('peak',{'pk':(60001,91000)}),('impulse',{'imp':(1000002,1500000)}),('missing onset',{'n':(0,1)}),('inconsistent onset speed',{'n':(0,1),'sp':(100000,0)})]:
  q=make();obs(q,0);k={'n':(1,1),'sp':(0,0)};k.update(kwargs);rc=sample(q,0,**k)
  ck(label+' actual evidence violation latches failure',rc==-5 and q.status()[5]==7 and q.status()[16]==1)
  b=q.save();ck(label+' duplicate unsafe same denial',sample(q,0,**k)==-5 and q.save()==b)
  ck(label+' no later automatic lift/drive',obs(q,1)==0 and lift(q,1)<0 and move(q,1)<0)
 for label,kw in [('bench peak',{'bp':175001}),('bench closure',{'bn':(1,0),'bs':(150001,0)}),('bench impulse',{'bi':(2000000,1000000)})]:
  q=make();obs(q,0);sample(q,0,n=(1,1));obs(q,1,2,2,r25=3)
  ck(label+' actual protective evidence unsafe',sample(q,1,2,mode=3,r25=3,**kw)==-5 and q.status()[5]==7)
 q=make();obs(q,0);sample(q,0,n=(1,1));obs(q,1,2,2,r25=3)
 ck('unsafe R25 latch remains even stable bench',empty(q,1,2,r25=5,lower=1,bp=140000,be=(1,1),bend=140000)==-5 and q.status()[5]==7 and obs(q,2,3,r25=4)==0 and lift(q,2)<0)
 q=make();obs(q,0);sample(q,0,n=(1,1))
 ck('stale or conflicting observation denied no mutation',(lambda b:obs(q,0,h=(0,0))<0 and q.save()==b)(q.save()))
 ck('new session invalidates old grant and baseline through external handoff',q.call('configure',203,11,101,1,201,9,2,202,9,140000,150000,150000,25000,60000,100000,3,175000,150000)==0 and lift(q,0)<0 and q.status()[23]==1)
 q=make();obs(q,0);sample(q,0,n=(1,1));b=q.save();bad=bytearray(b);bad[-1]^=1;r=g.state();ck('tampered snapshot refused',r.load(bytes(bad))<0);ck('unmodified snapshot restored',r.load(b)==0 and r.save()==b)
 # Independently calculate temporal contact epochs, readiness, and no stale carry credit.
 for seed in range(2600,2616):
  rng=random.Random(seed);q=make(4);ends=[0,0];ep=[0,0];streak=0;active=0;valid=[0,0];st=0;pro=0;rev=1;route=0;r25=0
  for t in range(200):
   # Separate actual geometric evidence from last applied hand flags.
   h=[int(rng.random()<.98) for _ in range(2)];gr=[int(rng.random()<.98) for _ in range(2)];c=[1,1];pr=int(rng.random()<.98)
   if not all(h):streak=0
   for i in (0,1):
    if not h[i]:valid[i]=0
   if not all(gr):streak=0
   assert obs(q,t,rev,route,tuple(c),tuple(h),tuple(gr),pr,r25)==0
   exp_lift=all(h) and all(gr) and pr==1
   exp_move=exp_lift and streak>=4 and all(valid) and all(ends)
   ck(f'{seed}/{t} independent actual precontact/transfer gate', (lift(q,t)==0)==exp_lift and (move(q,t,rev)==0)==exp_move)
   new=[int(rng.random()<.93) for _ in range(2)];n=[int(new[i] and not ends[i]) for i in (0,1)]
   for i in (0,1):
    if new[i] and ends[i] and rng.random()<.04:n[i]=1
    if n[i]:ep[i]+=n[i];valid[i]=1
    if not new[i]:valid[i]=0
   ready=int(all(new) and rng.random()<.97);mode=int(exp_move and rng.random()<.7);ends=new
   if any(n):streak=0
   qualified=all(new) and all(valid) and ready and exp_lift
   streak=streak+1 if qualified else 0
   actual=mode and qualified and streak>=4 and not any(n)
   if actual:st=4;active+=1
   elif qualified and streak>=4:st=3
   elif all(new) and all(valid):st=2
   elif any(new):st=1
   else:st=0
   rc=sample(q,t,rev,mode=mode,n=tuple(n),sp=tuple(100000*x for x in n),imp=tuple([816667,1516667][i]*new[i] for i in (0,1)),comp=tuple([4900,9100][i]*new[i] for i in (0,1)),pk=tuple([49000,91000][i]*new[i] for i in (0,1)),end=tuple(new),ready=ready,r25=r25)
   ck(f'{seed}/{t} independent epoch/continuous transfer/actual credit',rc==(0 if not mode or actual else -6) and q.status()[5:16]==[st,0,streak,active,0,*ep,*ep,*new])
   if t%50==49:
    b=q.save();r=g.state();ck(f'{seed}/{t} independent snapshot',r.load(b)==0 and r.save()==b);q=r
 o={'pass':sum(x['pass'] for x in tests),'fail':sum(not x['pass'] for x in tests),'tests':tests};(a.out/'GATE-TESTS.json').write_text(json.dumps(o,indent=2)+'\n');print(o['pass'],o['fail'],[x for x in tests if not x['pass']][:10]);return bool(o['fail'])
if __name__=='__main__':raise SystemExit(main())
