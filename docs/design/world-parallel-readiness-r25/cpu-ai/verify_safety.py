import ctypes as C, argparse,pathlib,json,random
H=pathlib.Path(__file__).resolve().parent
U=C.c_uint64;I=C.c_int64;N=C.c_int;P=C.c_void_p
API={'configure':[U]*12,'observe':[U]*5+[N]*11,'can_lift':[U]*7,'can_move':[U]*8,'can_protect':[U]*7+[N,U,U],'sample':[U]*5+[N,I,U,U,U,N,N],'status':[U,U,C.POINTER(U)],'save':[P,C.c_size_t],'load':[P,C.c_size_t]}
class Safety:
 def __init__(self,lib):
  self.lib=C.CDLL(str(lib.resolve())); self.f={}
  for k,args in API.items():
   f=getattr(self.lib,'livs_r25_safety_'+k);f.argtypes=[P]+args;f.restype=C.c_size_t if k=='save' else N;self.f[k]=f
  for k,args,ret in [('create',[],P),('destroy',[P],None)]:
   f=getattr(self.lib,'livs_r25_safety_'+k);f.argtypes=args;f.restype=ret;self.f[k]=f
 def state(self):return State(self)
class State:
 def __init__(self,a):self.a=a;self.p=a.f['create']()
 def __del__(self):
  if self.p:self.a.f['destroy'](self.p)
 def call(self,k,*args):return self.a.f[k](self.p,*args)
 def save(self):
  n=self.call('save',None,0);b=C.create_string_buffer(n);assert self.call('save',b,n)==n;return bytes(b)
 def load(self,b):return self.call('load',b,len(b))
 def status(self,o=201,s=10):
  b=(U*16)();assert self.call('status',o,s,b)==0;return list(b)
def main():
 p=argparse.ArgumentParser();p.add_argument('--lib',type=pathlib.Path,default=H/'liblivs_safety_r25.so');p.add_argument('--out',type=pathlib.Path,default=H);o=p.parse_args();a=Safety(o.lib);tests=[]
 def ck(n,x):tests.append({'test':n,'pass':bool(x)})
 ids=(201,10,100);a1=(1,1001,1);a2=(2,1002,1)
 def make():
  s=a.state();assert s.call('configure',*ids,*a1,*a2,120,60000,150000)==0;return s
 def obs(s,t,rev,route=0,c=(1,1),h=(1,1),g=(1,1),tr=(1,1),pred=1,sup=1,settled=0):
  return s.call('observe',t,*ids,rev,route,*c,*h,*g,*tr,pred,sup,settled)
 def move(s,t,rev,actor=a1):return s.call('can_move',t,*ids,rev,*actor)
 def lift(s,t,actor=a1):return s.call('can_lift',t,*ids,*actor)
 def protect(s,t,mode=2,brake=60000,down=0,actor=a1):return s.call('can_protect',t,*ids,*actor,mode,brake,down)
 def sample(s,t,rev,mode=0,work=0,brake=0,down=0,impact=0,sweep=1,stable=0):return s.call('sample',t,*ids,rev,mode,work,brake,down,impact,sweep,stable)
 s=make()
 ck('no observation no movement',move(s,0,1)<0)
 ck('precontact lift denied',obs(s,0,1,h=(0,1),tr=(0,0),sup=0)==0 and lift(s,0)<0)
 ck('actual contact but inadequate capacity denies lift',obs(s,1,1,pred=0,tr=(0,0),sup=0)==0 and lift(s,1)<0)
 ck('actual unknown capacity denies lift',obs(s,2,1,pred=2,tr=(0,0),sup=0)==0 and lift(s,2)<0)
 ck('measured and predicted body ready allows lift before transfer',obs(s,3,1,tr=(0,0),sup=0)==0 and lift(s,3)==0 and move(s,3,1)<0)
 ck('fresh bilateral transfer enables active, not yet movement',obs(s,4,1)==0 and move(s,4,1)==0 and move(s,4,1,a2)==0 and s.status()[5]==0)
 ck('wrong lease and stale observation',move(s,4,1,(1,1001,2))<0 and move(s,5,1)<0)
 ck('protect not propulsion under known route',protect(s,4)<0)
 ck('active actual move sample records once',sample(s,4,1,1,12)==0 and s.status()[7]==1 and sample(s,4,1,1,12)==0 and s.status()[7]==1)
 b=s.save();ck('conflicting duplicate no mutation',sample(s,4,1,1,13)<0 and b==s.save())
 ck('new unknown observed stops before motion',obs(s,5,2,2)==0 and move(s,5,2)<0 and s.status()[5]==2 and s.status()[6]==2)
 ck('protect despite unknown route bounded separate',protect(s,5)==0 and protect(s,5,3,60000,120)==0 and protect(s,5,3,60001,120)<0 and protect(s,5,3,60000,121)<0)
 ck('brake work nonpositive, no active credit',sample(s,5,2,2,-120,35000)==0 and s.status()[7:10]==[1,1,0])
 ck('new route revision clear but no settle cannot resume',obs(s,6,3)==0 and move(s,6,3)<0 and protect(s,6,3,40000,80)==0)
 ck('descent sample separate, no credit',sample(s,6,3,3,-50,40000,80,500)==0 and s.status()[5]==3 and s.status()[7:11]==[1,1,1,0])
 b=s.save();r=a.state();ck('mid-protect snapshot exact',r.load(b)==0 and r.save()==b and r.status()==s.status());s=r
 ck('stable bench observation after real descent',obs(s,7,3,h=(1,1),tr=(0,0),sup=0,settled=1)==0 and s.status()[5]==4 and s.status()[10]==1 and move(s,7,3)<0)
 ck('fresh clear relift only',lift(s,7)==0)
 ck('requalified actual support resumes exactly once',obs(s,8,3)==0 and move(s,8,3)==0 and s.status()[13]==0 and sample(s,8,3,1,8)==0 and s.status()[13]==1)
 ck('subsequent same fresh route no repeated resume',obs(s,9,3)==0 and s.status()[13]==1)
 q=make();obs(q,0,1)
 ck('transient lift readiness does not imply actual active drive',q.status()[5]==0 and move(q,0,1)==0 and sample(q,0,1,0)==0)
 ck('partial support during initial lift does not trigger stop',obs(q,1,1,sup=0)==0 and q.status()[5]==0 and move(q,1,1)<0 and lift(q,1)==0)
 ck('actual active sample only then active latch',obs(q,2,1)==0 and sample(q,2,1,1)==0 and q.status()[5]==1)
 ck('same partial current support after real active motion stops',obs(q,3,1,sup=0)==0 and q.status()[5]==2 and move(q,3,1)<0)
 q=make();obs(q,0,1);sample(q,0,1,1);obs(q,1,2,2);sample(q,1,2,3,down=100)
 ck('lost protection during descent cannot conceal unsafe idle fall',obs(q,2,2,2,h=(0,1),sup=0)==0 and sample(q,2,2,0,down=2085,impact=200000)==-5 and q.status()[5]==5 and q.status()[11]==1)
 ck('later stable lower plane does not erase unsafe fall',obs(q,3,2,2,sup=0,settled=1)==0 and q.status()[5]==5 and q.status()[10]==0)
 ck('fresh route cannot grant after unsafe fall',obs(q,4,3)==0 and move(q,4,3)<0 and lift(q,4)<0)
 q=make();obs(q,0,1);sample(q,0,1,1);obs(q,1,2,2);sample(q,1,2,3)
 ck('idle gap with no support cannot reuse old lower sample',obs(q,2,2,2,sup=0)==0 and sample(q,2,2,0)==0 and obs(q,3,2,2,sup=0,settled=1)==0 and q.status()[5]==3 and q.status()[10]==0)
 # negative loops for any missing/unknown current evidence
 for field in ['consent','contact','ground','transfer','predicted','supported']:
  for bad in (0,2):
   q=make();obs(q,0,1);sample(q,0,1,1)
   args={'c':(bad,1)} if field=='consent' else {'h':(bad,1)} if field=='contact' else {'g':(bad,1)} if field=='ground' else {'tr':(bad,1)} if field=='transfer' else {'pred':bad} if field=='predicted' else {'sup':bad}
   ck(f'live {field}={bad} denies move',obs(q,1,1,**args)==0 and move(q,1,1)<0 and q.status()[5]==2)
   ck(f'live {field}={bad} protective distinct', (protect(q,1)==0)==(field=='predicted') and (protect(q,1,3,0,100)==0)==(field in ('predicted','transfer')))
 # Positive work, excessive realized force, speed, impact, unknown sweep: no credited protection; failure remains.
 for label,kwargs in [('work',{'work':1}),('force',{'brake':60001}),('velocity',{'down':121}),('impact',{'impact':150001}),('sweep',{'sweep':2})]:
  q=make();obs(q,0,1);sample(q,0,1,1);obs(q,1,2,2)
  ck(label+' realized violation retained',sample(q,1,2,3,**kwargs)==-5 and q.status()[5]==5 and q.status()[11]==1 and q.status()[7]==1)
  b=q.save();ck(label+' duplicate failure same result bytes',sample(q,1,2,3,**kwargs)==-5 and q.save()==b)
  ck(label+' no automatic resume',obs(q,2,3)==0 and move(q,2,3)<0)
 q=make();obs(q,0,1);sample(q,0,1,1);obs(q,1,2,2)
 ck('same revision differing observation denied',obs(q,1,2,0)<0 and obs(q,2,2,0)<0)
 ck('old route and stale tick denied',obs(q,0,1)<0 and obs(q,2,1)<0)
 ck('unauthorized sample no mutation', (lambda b:sample(q,1,2,1)<0 and q.save()==b)(q.save()))
 ck('unknown no descent not settled',obs(q,2,2,2,sup=0,settled=1)==0 and q.status()[5]==2)
 q=make();obs(q,0,1);sample(q,0,1,1);obs(q,1,2,2);sample(q,1,2,3)
 ck('settled physical outcome needs fresh route revision',obs(q,2,2,2,sup=0,settled=1)==0 and q.status()[5]==4 and lift(q,2)<0 and move(q,2,2)<0)
 ck('wrong object or baseline no authorization',q.call('can_move',2,202,10,100,2,*a1)<0 and q.call('can_protect',2,201,10,101,*a1,2,0,0)<0)
 b=q.save();bad=bytearray(b);bad[-1]^=1;r=a.state();ck('corrupt snapshot denied',r.load(bytes(bad))<0);ck('exact snapshot accepted',r.load(b)==0 and r.save()==b)
 ck('prior token cannot authorize after native new session handoff',r.call('configure',201,11,101,1,2001,2,2,2002,2,120,60000,150000)==0 and r.call('can_move',2,*ids,2,*a1)<0 and r.status()[15]&64)
 ck('same prior grant pair cannot rebind',r.call('configure',201,12,102,*a1,*a2,120,60000,150000)<0)
 # independent oracle for mixed current evidence and requalification sequences.
 for seed in range(2500,2516):
  rng=random.Random(seed);q=make();mode=0;rev=1;route=0;stoprev=0;counts=[0]*5;resumes=0;lastmode=0
  for t in range(200):
   if t and rng.random()<.08:rev+=1;route=rng.randrange(3)
   # Independently generate a viable or invalid observed current condition.
   f=[1 if rng.random()<.96 else rng.choice([0,2]) for _ in range(10)]
   c,h,g,tr=tuple(f[:2]),tuple(f[2:4]),tuple(f[4:6]),tuple(f[6:8]);pr,su=f[8:10];st=int(mode==3 and rng.random()<.15)
   allowed_c=c==(1,1);allowed_g=g==(1,1);allowed_h=h==tr==(1,1);ready=allowed_c and allowed_g and allowed_h and pr==su==1
   if mode==0:
    if su==1 and (route!=0 or not ready):mode=2;stoprev=rev
   elif mode==1 and (route!=0 or not ready):mode=2;stoprev=max(stoprev,rev)
   elif mode in (2,3):
    if route!=0:stoprev=max(stoprev,rev)
    if mode==3 and counts[2] and st and lastmode==3:mode=4;counts[3]+=1
   
   assert obs(q,t,rev,route,c,h,g,tr,pr,su,st)==0
   want_move=(mode in (0,1) or mode==4 and rev>stoprev) and ready and route==0
   want_protect=mode in (2,3) and allowed_c and allowed_g and allowed_h and su==1
   want_lower=mode in (2,3) and allowed_c and allowed_g and h==(1,1) and su==1
   want_lift=allowed_c and allowed_g and h==(1,1) and pr==1 and (mode in (0,1) or mode==4 and route==0 and rev>stoprev)
   ck(f'{seed}/{t} independent exact gates', (move(q,t,rev)==0)==want_move and (protect(q,t)==0)==want_protect and (protect(q,t,3,0,100)==0)==want_lower and (lift(q,t)==0)==want_lift)
   m=1 if want_move else 3 if want_lower and (not want_protect or rng.random()<.8) else 2 if want_protect else 0
   settle=int(m==3 and rng.random()<.05)
   assert sample(q,t,rev,m, -100 if m in (2,3) else 20 if m==1 else 0, 1000 if m in (2,3) else 0, 60 if m==3 else 0,300 if m==3 else 0,1,settle)==0
   if m==1:counts[0]+=1;resumes+=int(mode==4);mode=1
   elif m==2:counts[1]+=1
   elif m==3:
    counts[2]+=1;mode=3
    if settle:mode=4;counts[3]+=1
   lastmode=m
   expected=[10,100,t,rev,route,mode,stoprev,*counts,t,resumes,lastmode,int(allowed_c)+2*int(allowed_g)+4*int(allowed_h)+8*int(pr==1)+16*int(su==1)+32*st]
   ck(f'{seed}/{t} independent exact counters',q.status()==expected)
   if t%50==49:
    b=q.save();r=a.state();ck(f'{seed}/{t} independent snapshot',r.load(b)==0 and r.save()==b and r.status()==q.status());q=r
 out={'pass':sum(x['pass'] for x in tests),'fail':sum(not x['pass'] for x in tests),'tests':tests};(o.out/'SAFETY-TESTS.json').write_text(json.dumps(out,indent=2)+'\n');print(out['pass'],out['fail'],[x for x in tests if not x['pass']][:10]);return int(out['fail']>0)
if __name__=='__main__':raise SystemExit(main())
