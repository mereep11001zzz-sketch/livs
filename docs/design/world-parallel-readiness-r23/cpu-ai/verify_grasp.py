import ctypes as c,pathlib,argparse,random,itertools,fractions
from verify_frontier_r23 import jwrite,U,I,P,SZ
from verify_slot import State
H=pathlib.Path(__file__).resolve().parent
class Grasp:
 def __init__(self,lib):
  self.a=c.CDLL(str(lib));act=[P,U,U,U,U,U,U]
  specs=[('create',[],P),('destroy',[P],None),('bind_clock',[P,U,U],I),('sync',[P,U],I),('clock_status',[P,c.POINTER(U)],I),('bind',act+[I,U],I),('contact',act+[I,I,U],I),('can_support',act+[U],I),('release',act,I),('status',[P,U,c.POINTER(U)],I),('save',[P,P,SZ],SZ),('load',[P,P,SZ],I),('choose',[I,U,c.POINTER(I),SZ,c.POINTER(U),c.POINTER(c.c_ubyte),c.POINTER(U),c.POINTER(I),c.POINTER(U)],I)]
  for n,args,ret in specs:
   f=getattr(self.a,'livs_r23_grasp_'+n);f.argtypes=args;f.restype=ret;setattr(self,n,f)
 def state(self):return State(self)
 def choose2(self,com,w,points,caps,status,cost):
  n=len(points);ix=(I*2)();r=(U*2)();rc=self.choose(com,w,(I*n)(*points),n,(U*2)(*caps),(c.c_ubyte*(2*n))(*status),(U*(2*n))(*cost),ix,r)
  return rc,list(ix),list(r)
def oracle(com,w,points,caps,st,cost):
 n=len(points);candidates=[]
 for i,j in itertools.permutations(range(n),2):
  if st[i]!=0 or st[n+j]!=0 or not min(points[i],points[j])<com<max(points[i],points[j]):continue
  f1=fractions.Fraction(w*(points[j]-com),points[j]-points[i]);f2=w-f1
  if not 0<f1<=caps[0] or not 0<f2<=caps[1]:continue
  r1=(2*f1.numerator+f1.denominator)//(2*f1.denominator);r2=w-r1
  if not 0<r1<=caps[0] or not 0<r2<=caps[1]:continue
  candidates.append((cost[i]+cost[n+j],points[i],points[j],i,j,r1,r2))
 if not candidates:return 1,[-1,-1],[0,0]
 x=min(candidates);return 0,list(x[3:5]),list(x[5:7])
def main():
 p=argparse.ArgumentParser();p.add_argument('--lib',type=pathlib.Path,default=H/'liblivs_route_r23.so');p.add_argument('--out',type=pathlib.Path,default=H);o=p.parse_args();a=Grasp(o.lib);tests=[];ev={}
 def ck(n,x):tests.append({'test':n,'pass':bool(x)})
 # Tested model uses no constants for COM or support points; inputs below illustrate withheld and arbitrary cases.
 tuples=[
  ('withheld_open',650,120000,[150,500,950],[50000,90000],[0]*6,[100,200,900,900,400,100]),
  ('withheld_blocked_endpoint_clear_but_path_no',650,120000,[150,500,950],[50000,90000],[1,0,0,0,0,0],[100,200,900,900,400,100]),
  ('withheld_unknown_path',650,120000,[150,950],[50000,90000],[2,0,0,2],[100]*4),
  ('swapped_caps',650,120000,[150,500,950],[90000,50000],[0]*6,[100,100,900,900,100,100]),
  ('translated_scaled_geometry',-320,78000,[-880,-150,460],[45000,75000],[0]*6,[300,200,100,500,400,300]),
  ('outside_com',1000,120000,[0,500],[90000,90000],[0]*4,[1]*4),
  ('strict_positive_force',0,120000,[0,500],[120000,120000],[0]*4,[1]*4),
  ('too_little_capacity',650,120000,[150,950],[40000,70000],[0]*4,[100]*4)]
 for name,com,w,po,cap,st,cost in tuples:
  result=a.choose2(com,w,po,cap,st,cost);ck(name+' independent rational oracle',result==oracle(com,w,po,cap,st,cost));ev[name]={'candidate_mm':po,'result':result}
 ck('withheld open chooses actual 150/950, force45/75N',ev['withheld_open']['result']==(0,[0,2],[45000,75000]))
 ck('blocked path picks feasible alternate or defers, never crosses blocked',ev['withheld_blocked_endpoint_clear_but_path_no']['result'][1][0]!=0)
 ck('unknown path honest defer',ev['withheld_unknown_path']['result'][0]==1)
 rng=random.Random(2201)
 for k in range(512):
  n=rng.randrange(2,9);po=rng.sample(range(-1000,1001),n);com=rng.randrange(-1200,1201);w=rng.randrange(100,200001);cap=[rng.randrange(0,200001) for _ in range(2)];st=[rng.choices([0,1,2],[6,1,2])[0] for _ in range(n*2)];cost=[rng.randrange(0,5000) for _ in range(n*2)]
  got=a.choose2(com,w,po,cap,st,cost);ck('random rational oracle '+str(k),got==oracle(com,w,po,cap,st,cost))
  order=list(range(n));rng.shuffle(order);p2=[po[i] for i in order];st2=[st[i+j*n] for j in range(2) for i in order];cost2=[cost[i+j*n] for j in range(2) for i in order];q=a.choose2(com,w,p2,cap,st2,cost2)
  ck('random input permutation '+str(k),q[0]==got[0] and q[2]==got[2] and (got[0]!=0 or [po[i] for i in got[1]]==[p2[i] for i in q[1]]))
 ck('duplicate material invalid',a.choose2(0,100,[1,1],[100,100],[0]*4,[1]*4)[0]<0)
 ck('malformed unknown code invalid',a.choose2(0,100,[-1,1],[100,100],[0,3,0,0],[1]*4)[0]<0)
 s=a.state();assert s.call('bind_clock',0,0)==0
 def do(n,t,actor,*rest,session=10,grant=None,lease=1,obj=201):
  return s.call(n,t,obj,session,actor,1000+actor if grant is None else grant,lease,*rest)
 def neg(name,fn):
  b=s.save();ck(name,fn()<0 and s.save()==b)
 def stat(actor):return s.get('status',10,actor)
 ck('both exact plan bind independently',do('bind',0,1,150,1000)==0 and do('bind',0,2,950,1000)==0)
 neg('wrong object cannot contact',lambda:do('contact',0,1,150,1,1,obj=202))
 neg('wrong actor grant cannot contact',lambda:do('contact',0,1,150,1,1,grant=1002))
 neg('wrong measured material contact denied',lambda:do('contact',0,1,151,1,1))
 neg('planned endpoint alone no support',lambda:do('can_support',0,1,1))
 ck('actual non-contact recorded',do('contact',0,1,140,0,1)==0 and stat(1)[9]==0)
 neg('non-contact no support',lambda:do('can_support',0,1,1))
 neg('contradictory same tick contact denied',lambda:do('contact',0,1,150,1,2))
 ck('other actor actual contact independently',do('contact',0,2,950,1,2)==0 and do('can_support',0,2,2)==0)
 s.advance(1);neg('old receipt stale next physical tick',lambda:do('can_support',1,2,2))
 ck('both fresh actual contact',do('contact',1,1,150,1,3)==0 and do('contact',1,2,950,1,4)==0 and do('can_support',1,1,3)==0 and do('can_support',1,2,4)==0)
 b=s.save();ck('exact contact retransmission idempotent',do('contact',1,2,950,1,4)==0 and s.save()==b)
 neg('cross actor receipt denies',lambda:do('can_support',1,1,4))
 q=a.state();ck('physical contact checkpoint exact',q.load(b)==0 and q.save()==b)
 s.advance(2);neg('reused receipt denied',lambda:do('contact',2,1,150,1,3))
 ck('fresh observed loss recorded',do('contact',2,1,155,0,5)==0);neg('loss cannot support',lambda:do('can_support',2,1,5))
 ck('old contact invalid after loss',stat(1)[9]==0)
 ck('release old grant',do('release',2,1)==0)
 neg('old exact grant cannot rebind',lambda:do('bind',2,1,150,1000,session=11))
 ck('new grant+lease binds fresh material',do('bind',2,1,500,1000,session=11,grant=2001,lease=2)==0)
 b=s.save();ck('old exact release replay harmless',do('release',2,1)==0 and s.save()==b)
 neg('old session cannot use successor',lambda:do('can_support',2,1,5))
 neg('old receipt cannot claim new session',lambda:do('contact',2,1,500,1,3,session=11,grant=2001,lease=2))
 ck('fresh successor actual contact',do('contact',2,1,500,1,6,session=11,grant=2001,lease=2)==0)
 neg('wrong lease no physical cap',lambda:do('can_support',2,1,6,session=11,grant=2001,lease=1))
 b=s.save();q=a.state();ck('history after handoff exact reopen',q.load(b)==0 and q.save()==b);neg('tampered checkpoint denied',lambda:s.load(b[:-1]+bytes([b[-1]^1])))
 s.advance(42);neg('expired deadline blocks fresh contact',lambda:do('contact',42,1,500,1,7,session=11,grant=2001,lease=2))
 ck('scope actor-specific current proof after expiry false',stat(1)[9]==0)
 jwrite(o.out/'GRASP-TESTS.json',{'pass':sum(x['pass'] for x in tests),'fail':sum(not x['pass'] for x in tests),'tests':tests,'evidence':ev,'oracle_cases':512,'seed':2201});print([x for x in tests if not x['pass']]);return int(any(not x['pass'] for x in tests))
if __name__=='__main__':raise SystemExit(main())
