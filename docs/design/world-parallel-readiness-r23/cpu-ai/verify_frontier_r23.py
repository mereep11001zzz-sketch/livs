"""Independent test entry for R12 observed-memory/frontier C ABI, no truth in API."""
from __future__ import annotations
import argparse,ctypes as c,hashlib,json,pathlib,random,collections
HERE=pathlib.Path(__file__).resolve().parent
P=c.c_void_p;I=c.c_int;U=c.c_uint64;SZ=c.c_size_t;CP=c.c_char_p;B=c.c_ubyte
DIR=((1,0),(-1,0),(0,1),(0,-1))
INF=10**9
def jwrite(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
def sha(b):return hashlib.sha256(b).hexdigest()
class API:
 def __init__(self,p):
  a=c.CDLL(str(p))
  for n,args,ret in [
   ('create',[],P),('destroy',[P],None),('decide',[P,U,I,I,I,I,I,I,c.POINTER(B),I,I,I,c.POINTER(I)],I),
   ('feedback',[P,U,I,I,I,I],I),('save',[P,P,SZ],SZ),('load',[P,P,SZ],I),
   ('identity',[P,CP,CP,CP,CP],I),('stats',[P,c.POINTER(U)],I),('observation_stats',[P,c.POINTER(U)],I),('temporal_stats',[P,c.POINTER(U)],I),('set_task',[P,U,I,I,I,I,I,U,c.c_uint,c.c_uint],I),('set_permission',[P,U,U,I],I),('active_goal',[P,c.POINTER(I)],I),('task_status',[P,c.POINTER(U)],I),('set_priority',[P,U,U,I,I],I),('select',[P,U],I),('active_primary',[P,c.POINTER(I)],I),('task_status_id',[P,U,c.POINTER(U)],I),('schedule_status',[P,c.POINTER(U)],I),('resolve_consult',[P,U,I],I),('set_effect',[P,U,I],I),('set_effect_permission',[P,U,U,I],I),('can_effect',[P,U,U],I),('commit_effect',[P,U,U,U],I),('effect_status',[P,U,c.POINTER(U)],I),('clock_bind',[P,U,U],I),('clock_sync',[P,U],I),('clock_status',[P,c.POINTER(U)],I),('set_window',[P,U,U,U,U,U],I),('begin_effect',[P,U,U],I),('effect_step',[P,U,U,I],I),('window_status',[P,U,c.POINTER(U)],I),('civil_to_q',[I,I,I,I,I,I,I,c.POINTER(U)],I),('civil_from_q',[U,I,c.POINTER(I)],I),('set_occurrence',[P,U,U,U,U,I,c.POINTER(I),c.POINTER(I),U,U,I,U],I),('occurrence_status',[P,U,c.POINTER(U)],I),('set_binding',[P,U,U,U,U],I),('book_bound',[P,U,U,U,U,U],I),('begin_bound',[P,U,U,U,U,U,c.POINTER(c.c_int64),U],I),('can_bound',[P,U,U,U,U,U],I),('bound_step',[P,U,U,U,U,U,I],I),('commit_bound',[P,U,U,U,U,U,U,U],I),('release_bound',[P,U,U,U,U,U],I),('binding_status',[P,U,c.POINTER(U),c.POINTER(c.c_int64)],I)]:
   f=getattr(a,'livs_r23_route_'+n);f.argtypes=args;f.restype=ret;setattr(self,n,f)
 def state(self):return State(self)
class State:
 def __init__(self,a):self.a=a;self.p=a.create()
 def close(self):
  if self.p:self.a.destroy(self.p);self.p=None
 def __del__(self):self.close()
 def decide(self,t,cur,target,w,d,g,origin=(0,0),res=50):
  arr=(B*len(g)).from_buffer_copy(bytes(g));out=(I*2)(99,99)
  rc=self.a.decide(self.p,t,*cur,*target,w,d,arr,*origin,res,out)
  return rc,tuple(out)
 def feedback(self,t,dr,commit,progress):return self.a.feedback(self.p,t,*dr,commit,progress)
 def save(self):
  n=self.a.save(self.p,None,0);b=c.create_string_buffer(n);assert self.a.save(self.p,b,n)==n
  return b.raw
 def load(self,b):return self.a.load(self.p,c.create_string_buffer(b),len(b))
 def stats(self):
  out=(U*6)();assert self.a.stats(self.p,out)==0;return list(out)
 def ostats(self):
  out=(U*8)();assert self.a.observation_stats(self.p,out)==0;return list(out)
 def tstats(self):
  out=(U*8)();assert self.a.temporal_stats(self.p,out)==0;return list(out)
 def set_task(self,id,primary,fallback,allow,deadline,explore,wait):return self.a.set_task(self.p,id,*primary,*fallback,allow,deadline,explore,wait)
 def permission(self,id,rev,allow):return self.a.set_permission(self.p,id,rev,allow)
 def active(self):
  out=(I*2)();assert self.a.active_goal(self.p,out)==0;return tuple(out)
 def task(self):
  out=(U*12)();assert self.a.task_status(self.p,out)==0;return list(out)
 def identity(self,a=b'liv:w131-aya',w=b'r23-A-alt78',b=b'candidate',l=b'lease-r23-aya'):return self.a.identity(self.p,a,w,b,l)

def idx(w,d,p):
 x,z=p;return z*w+x if 0<=x<w and 0<=z<d else -1
def plus(a,b):return a[0]+b[0],a[1]+b[1]
def md(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
def bfs(w,d,mem,start,failed):
 """Independent deque BFS on known-clear graph; input known observations only."""
 dist={start:0};q=collections.deque([start])
 while q:
  p=q.popleft()
  for dr in DIR:
   nxt=plus(p,dr);i=idx(w,d,nxt)
   if i>=0 and mem[i]==0 and (p,nxt) not in failed and nxt not in dist:
    dist[nxt]=dist[p]+1;q.append(nxt)
 return dist
def oracle(w,d,mem,start,goal,failed,dr):
 # Exact known shortest route or optimal optimistic frontier criterion.
 if start==goal or mem[idx(w,d,goal)]==1:return dr==(0,0),'arrived_or_blocked_target'
 dist=bfs(w,d,mem,start,failed)
 nxt=plus(start,dr);ni=idx(w,d,nxt)
 if goal in dist:
  if dr not in DIR or ni<0 or mem[ni]!=0 or (start,nxt) in failed:return False,'known_goal'
  return bfs(w,d,mem,nxt,failed).get(goal,INF)==dist[goal]-1,'known_goal'
 front=[]
 for p,travel in dist.items():
  for z in DIR:
   q=plus(p,z);i=idx(w,d,q)
   if i>=0 and mem[i]==2 and (p,q) not in failed:front.append((travel+1+md(q,goal),p,q,travel))
 if not front:return dr==(0,0),'no_frontier'
 val=min(x[0] for x in front)
 if dr not in DIR or ni<0 or (start,nxt) in failed:return False,'frontier'
 if mem[ni]==2:
  return any(cost==val and p==start and q==nxt for cost,p,q,travel in front),'frontier_probe'
 if mem[ni]!=0:return False,'frontier'
 distnext=bfs(w,d,mem,nxt,failed)
 return any(cost==val and distnext.get(p,INF)==travel-1 for cost,p,q,travel in front),'frontier'

def merge(old,raw,failed,w,d):
 mem=list(old)
 for i,x in enumerate(raw):
  if x!=2:mem[i]=x
 clean={(a,b) for a,b in failed if old[idx(w,d,a)]==mem[idx(w,d,a)] and old[idx(w,d,b)]==mem[idx(w,d,b)]}
 return mem,clean

class TemporalOracle:
 """Separate Python memory + time policy, independent from C++ serialization."""
 def __init__(self,w,d):
  self.w=w;self.d=d;self.mem=[2]*(w*d);self.records={};self.retry_proposals=0;self.retry_success=0;self.retry_denials=0;self.transition_releases=0
 def observe(self,t,raw):
  old=self.mem.copy()
  for i,x in enumerate(raw):
   if x!=2:self.mem[i]=x
  for pair,r in list(self.records.items()):
   a,b=map(lambda p:idx(self.w,self.d,p),pair)
   if old[a]!=self.mem[a] or old[b]!=self.mem[b]:
    del self.records[pair];self.transition_releases+=1;continue
   fresh=raw[a]==0 and raw[b]==0 and t>r['failure_tick']
   if fresh:
    r['streak']=min(2,r['streak']+1) if r['streak'] and t-r['clear_tick']==1 else 1
    r['clear_tick']=t
   else:r['streak']=0;r['clear_tick']=0
   r['eligible']=fresh and r['streak']>=2 and t-r['failure_tick']>=2**r['strikes']
  return self.mem,{k for k,v in self.records.items() if not v['eligible']}
 def proposal(self,cur,dr):
  if dr==(0,0):return
  pair=(cur,plus(cur,dr))
  if pair in self.records and self.records[pair]['eligible']:self.retry_proposals+=1
 def feedback(self,t,cur,dr,commit):
  if dr==(0,0):return
  pair=(cur,plus(cur,dr));old=self.records.get(pair)
  if commit:
   if old:
    if old['eligible']:self.retry_success+=1
    del self.records[pair]
  else:
   if old and old['eligible']:self.retry_denials+=1
   self.records[pair]={'failure_tick':t,'clear_tick':0,'strikes':min(6,old['strikes']+1) if old else 1,'streak':0,'eligible':False}
def ray(a,b):
 # Integer grid raster, test fixture only (not D's continuous physical visibility).
 x,z=a;tx,tz=b;dx=abs(tx-x);dz=-abs(tz-z);sx=1 if x<tx else -1;sz=1 if z<tz else -1;e=dx+dz
 while (x,z)!=(tx,tz):
  e2=2*e
  if e2>=dz:e+=dz;x+=sx
  if e2<=dx:e+=dx;z+=sz
  yield x,z

def observe(w,d,truth,p,radius):
 out=[2]*(w*d);out[idx(w,d,p)]=0
 for z in range(max(0,p[1]-radius),min(d,p[1]+radius+1)):
  for x in range(max(0,p[0]-radius),min(w,p[0]+radius+1)):
   if (x-p[0])**2+(z-p[1])**2>radius*radius:continue
   for q in ray(p,(x,z)):
    qi=idx(w,d,q);out[qi]=truth[qi]
    if truth[qi]==1:break
 return out

def simulate(a,w,d,truth,start,goal,radius=None,split=None,unexpected=()):
 s=a.state();cur=start;temporal=TemporalOracle(w,d);rows=[];blocked=0;cost=0;maxsteps=w*d*6;seen=set();bad=[]
 for t in range(maxsteps):
  if cur==goal:break
  if split is not None and t==split:
   data=s.save();q=a.state();assert q.load(data)==0 and q.save()==data;s.close();s=q
  raw=list(truth) if radius is None else observe(w,d,truth,cur,radius)
  mem,failed=temporal.observe(t,raw)
  rc,dr=s.decide(t,(cur[0]*50,cur[1]*50),(goal[0]*50,goal[1]*50),w,d,raw);assert rc==0
  ok,kind=oracle(w,d,mem,cur,goal,failed,dr);temporal.proposal(cur,dr)
  if not ok:bad.append({'t':t,'pos':cur,'dr':dr,'kind':kind})
  known=sum(x!=2 for x in mem);obs=s.ostats()
  if obs[1]!=known or obs[2]!=w*d-known or obs[7]!=sum(x!=2 for x in raw):bad.append({'t':t,'memory_stats_mismatch':obs,'known':known})
  if dr==(0,0):
   assert s.feedback(t,dr,1,0)==0;rows.append({'tick':t,'before':cur,'after':cur,'dir':dr,'commit':1,'kind':kind,'known':known,'visible':obs[7],'state':sha(s.save())});break
  nxt=plus(cur,dr);i=idx(w,d,nxt);assert i>=0
  prev=cur
  if truth[i]==1 or ((cur,nxt) in unexpected and (cur,nxt) not in seen):
   commit=0;blocked+=1;seen.add((cur,nxt))
  else:
   commit=1;cur=nxt;cost+=1
  assert s.feedback(t,dr,commit,50*(md(prev,goal)-md(cur,goal)))==0
  temporal.feedback(t,prev,dr,commit)
  rows.append({'tick':t,'before':prev,'after':cur,'dir':dr,'commit':commit,'kind':kind,'known':known,'visible':obs[7],'state':sha(s.save())})
 return {'reached':cur==goal,'steps':len(rows),'moves':cost,'blocked':blocked,'stats':s.stats(),'observation_stats':s.ostats(),'temporal_stats':s.tstats(),'rows':rows,'oracle_failures':bad,'state':sha(s.save())}

def main():
 p=argparse.ArgumentParser();p.add_argument('--lib',type=pathlib.Path,default=HERE/'liblivs_route_r23.so');p.add_argument('--out',type=pathlib.Path,default=HERE);opt=p.parse_args();opt.out.mkdir(parents=True,exist_ok=True);a=API(opt.lib);t=[]
 def ck(n,ok,d=None):t.append({'test':n,'pass':bool(ok),'detail':d})
 w,d=9,7;g=[0]*(w*d);s=a.state();initial=s.save();z=a.state()
 ck('初期保存復帰',z.load(initial)==0 and z.save()==initial)
 ck('identity R23',s.identity()==0)
 for k,v in [('a',b'other'),('w',b'r11-A-alt78'),('b',b'other'),('l',b'lease-r11-aya')]:ck('異identity '+k,s.identity(**{k:v})!=0)
 ck('不正座標無変更',s.decide(0,(-50,0),(400,0),w,d,g)[0]!=0 and s.save()==initial)
 bad=g.copy();bad[3]=3;ck('不正観測値無変更',s.decide(0,(0,0),(400,0),w,d,bad)[0]!=0 and s.save()==initial)
 rc,dr=s.decide(0,(0,0),(400,0),w,d,g);ck('既知目標へ正方向',rc==0 and dr==(1,0));pending=s.save()
 ck('同候補再送状態不変',s.decide(0,(0,0),(400,0),w,d,g)==(0,dr) and s.save()==pending)
 bad=g.copy();bad[-1]=2;ck('同tick異raw拒否',s.decide(0,(0,0),(400,0),w,d,bad)[0]!=0 and s.save()==pending)
 ck('保留復帰',z.load(pending)==0 and z.save()==pending)
 ck('異方向結果拒否',s.feedback(0,(0,1),0,0)!=0 and s.save()==pending)
 ck('変位未成立で進捗拒否',s.feedback(0,dr,0,50)!=0 and s.save()==pending)
 ck('実阻止受付',s.feedback(0,dr,0,0)==0);after=s.save()
 ck('再送結果同状態',s.feedback(0,dr,0,0)==0 and s.save()==after)
 ck('旧tick拒否',s.decide(0,(0,0),(400,0),w,d,g)[0]!=0 and s.save()==after)
 ck('矛盾結果拒否',s.feedback(0,dr,1,50)!=0 and s.save()==after)
 ck('保留復帰から同結果',z.feedback(0,dr,0,0)==0 and z.save()==after)
 raw=[2]*(w*d);raw[0]=0
 rc,newdr=s.decide(1,(0,0),(400,0),w,d,raw)
 ck('見えなくなっても既知記憶保持・阻止辺も保持',rc==0 and newdr!=(1,0) and s.ostats()[1]==w*d and s.ostats()[0]==1 and s.ostats()[7]==1)
 ck('異rawでも実知識不変なら改訂なし',s.ostats()[0]==1)
 s.feedback(1,newdr,0,0)
 rc,p=s.decide(2,(0,0),(400,0),w,d,raw);ck('閉じた開始点WAIT',rc==0 and p==(0,0));s.feedback(2,p,1,0)
 plan_count=s.stats()[0];rc,p=s.decide(3,(0,0),(400,0),w,d,raw)
 ck('経路なしキャッシュで再検索しない',rc==0 and p==(0,0) and s.stats()[0]==plan_count and s.ostats()[6]>=1);s.feedback(3,p,1,0)
 # Changing observation at a failed edge endpoint may allow re-evaluation.
 raw[1]=1;rc,p=s.decide(4,(0,0),(400,0),w,d,raw);s.feedback(4,p,1,0)
 raw[1]=0;rc,p=s.decide(5,(0,0),(400,0),w,d,raw)
 ck('端点の観測変化で失効し再検討',rc==0 and p==(1,0))
 bad=bytearray(s.save());bad[-10]^=1;old=z.save();ck('保存改変拒否状態不変',z.load(bytes(bad))!=0 and z.save()==old)
 # No truth supplied: vary hidden obstacle with exactly the same observed bytes.
 raw=[2]*(w*d);raw[0]=0;truth1=[0]*(w*d);truth2=truth1.copy();truth2[-2]=1
 z=a.state();s=a.state();ck('異なる真値でも同観測なら同提案・状態',truth1!=truth2 and s.decide(0,(0,0),(400,0),w,d,raw)==z.decide(0,(0,0),(400,0),w,d,raw) and s.save()==z.save())
 # R11 known 30 seed construction reproduced, compare independent shortest cost.
 known=[]
 for seed in range(30):
  rg=random.Random(1100+seed);w,d=19,13;start=(0,0);goal=(18,12);g=[1 if rg.random()<.27 else 0 for _ in range(w*d)];g[0]=g[-1]=0
  dist=bfs(w,d,g,start,set()).get(goal)
  r=simulate(a,w,d,g,start,goal)
  ck('既知最短経路回帰 '+str(seed),r['oracle_failures']==[] and (r['moves'] if r['reached'] else None)==dist)
  known.append({'seed':seed,'reference':dist,'actual':{k:v for k,v in r.items() if k not in ('rows',)}})
 # Synthetic visibility-only and obstacles, no waypoints.
 w,d=21,15;start=(1,7);goal=(19,7);g=[0]*(w*d)
 for zz in range(1,14):g[zz*w+10]=1
 r=simulate(a,w,d,g,start,goal,radius=3)
 ck('未知室内の視界frontier自動迂回到達',r['reached'] and r['oracle_failures']==[] and r['observation_stats'][3]>0)
 ck('部分観測と保存分割同一',simulate(a,w,d,g,start,goal,radius=3,split=5)==r)
 # U barrier: route must explore around; known goal only becomes reachable after bypass.
 u=[0]*(w*d)
 for zz in range(3,12):u[zz*w+10]=1
 for xx in range(5,11):u[3*w+xx]=u[11*w+xx]=1
 ucase=simulate(a,w,d,u,(7,7),goal,radius=3)
 ck('U字障害の未知探索',ucase['reached'] and ucase['oracle_failures']==[])
 closed=[0]*(w*d)
 for zz in range(d):closed[zz*w+10]=1
 no=simulate(a,w,d,closed,start,goal,radius=3)
 ck('全探索しても不可ならWAIT',not no['reached'] and no['rows'][-1]['dir']==(0,0) and no['oracle_failures']==[])
 unexpected=simulate(a,w,d,[0]*(w*d),start,goal,radius=3,unexpected=(((4,7),(5,7)),))
 ck('観測と異なる物理阻止→再探索',unexpected['reached'] and unexpected['blocked']==1 and unexpected['oracle_failures']==[] and unexpected['stats'][4]==1)
 # Unknown-edge probe allowed only single edge and local frontier, no map prefill.
 s=a.state();raw=[2]*(w*d);raw[idx(w,d,start)]=0
 rc,dr=s.decide(0,(50,350),(950,350),w,d,raw)
 ck('一未知辺だけの探索候補',rc==0 and dr in DIR and s.ostats()[4]==1 and s.ostats()[1]==1)
 ck('未知辺で阻止が記録できる',s.feedback(0,dr,0,0)==0 and s.stats()[4]==1)
 jwrite(opt.out/'KNOWN-REGRESSION.json',known)
 jwrite(opt.out/'FRONTIER-CONTROLS.json',{'wall':r,'u':ucase,'closed':no,'unexpected':unexpected})
 result={'scope':'synthetic visibility grid and independent known-graph/frontier BFS oracle, no W142 in this test','pass':sum(x['pass'] for x in t),'fail':sum(not x['pass'] for x in t),'tests':t}
 jwrite(opt.out/'TEST-RESULTS.json',result);print(json.dumps({'pass':result['pass'],'fail':result['fail'],'failed':[x for x in t if not x['pass']]},ensure_ascii=False));return int(result['fail']>0)
if __name__=='__main__':raise SystemExit(main())
