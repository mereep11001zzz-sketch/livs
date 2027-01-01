"""Independent C ABI verification and weighted Dijkstra baseline.
All maps in this script are synthetic; D native W142 evidence is audited separately.
"""
from __future__ import annotations
import argparse, ctypes as c, hashlib, heapq, json, pathlib, random, sys
HERE=pathlib.Path(__file__).resolve().parent
P=c.c_void_p;I=c.c_int;U=c.c_uint64;SZ=c.c_size_t;CP=c.c_char_p;B=c.c_ubyte
DIR=((1,0),(-1,0),(0,1),(0,-1))
def jwrite(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
def sha(b):return hashlib.sha256(b).hexdigest()
class API:
 def __init__(self,p):
  a=c.CDLL(str(p))
  for n,args,ret in [
   ('create',[],P),('destroy',[P],None),('decide',[P,U,I,I,I,I,I,I,c.POINTER(B),I,I,I,c.POINTER(I)],I),
   ('feedback',[P,U,I,I,I,I],I),('save',[P,P,SZ],SZ),('load',[P,P,SZ],I),
   ('identity',[P,CP,CP,CP,CP],I),('stats',[P,c.POINTER(U)],I)]:
   f=getattr(a,'livs_route_'+n);f.argtypes=args;f.restype=ret;setattr(self,n,f)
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
  out=(U*6)();assert self.a.stats(self.p,out)==0
  return list(out)
 def identity(self,a=b'liv:w131-aya',w=b'r11-A-alt78',b=b'candidate',l=b'lease-r11-aya'):return self.a.identity(self.p,a,w,b,l)
def idx(w,d,coord):
 x,z=coord
 return z*w+x if 0<=x<w and 0<=z<d else None
def dijkstra(w,d,g,start,goal,blocked=()):
 """Independent heap-based uniform-cost reference with tuple coordinates, no A* heuristic."""
 costs={start:0};q=[(0,start)];expanded=0
 if g[idx(w,d,goal)]==1 and start!=goal:return None,0
 while q:
  value,pos=heapq.heappop(q)
  if value!=costs[pos]:continue
  expanded+=1
  if pos==goal:return value,expanded
  for dr in DIR:
   p=(pos[0]+dr[0],pos[1]+dr[1]);i=idx(w,d,p)
   if i is None or g[i]==1 or (pos,p) in blocked:continue
   t=value+(4 if g[i]==2 else 1)
   if t<costs.get(p,10**10):costs[p]=t;heapq.heappush(q,(t,p))
 return None,expanded
def route(a,w,d,g,start,goal,split=None,unexpected=()):
 s=a.state();cur=start;rows=[];cost=0;seen=set();blocked=0;max_steps=w*d*4+1
 for tick in range(max_steps):
  if split is not None and tick==split:
   data=s.save();q=a.state();assert q.load(data)==0 and q.save()==data;s.close();s=q
  if cur==goal:break
  rc,dr=s.decide(tick,(cur[0]*50,cur[1]*50),(goal[0]*50,goal[1]*50),w,d,g);assert rc==0
  nxt=(cur[0]+dr[0],cur[1]+dr[1]);i=idx(w,d,nxt)
  if dr==(0,0):
   assert s.feedback(tick,dr,1,0)==0
   rows.append({'tick':tick,'direction':dr,'before':cur,'after':cur,'progress':0,'committed':1,'state_sha':sha(s.save())});break
  assert dr in DIR and i is not None and g[i]!=1
  prev=cur;old=abs(cur[0]-goal[0])+abs(cur[1]-goal[1])
  if (cur,nxt) in unexpected and (cur,nxt) not in seen:
   seen.add((cur,nxt));commit=0;blocked+=1
  else:
   commit=1;cur=nxt;cost+=4 if g[i]==2 else 1
  progress=50*(old-(abs(cur[0]-goal[0])+abs(cur[1]-goal[1])))
  assert s.feedback(tick,dr,commit,progress)==0
  rows.append({'tick':tick,'direction':dr,'before':prev,'after':cur,'progress':progress,'committed':commit,'state_sha':sha(s.save())})
 return {'reached':cur==goal,'cost':cost if cur==goal else None,'final':cur,'rows':rows,'stats':s.stats(),'blocked':blocked,'state_sha':sha(s.save())}
def main():
 p=argparse.ArgumentParser();p.add_argument('--lib',type=pathlib.Path,default=HERE/'liblivs_route.so');p.add_argument('--out',type=pathlib.Path,default=HERE);opt=p.parse_args();out=opt.out;out.mkdir(parents=True,exist_ok=True)
 a=API(opt.lib);tests=[]
 def ck(n,ok,d=None):tests.append({'test':n,'pass':bool(ok),'detail':d})
 w,d=7,5;g=[0]*(w*d);s=a.state();initial=s.save();z=a.state()
 ck('初期checkpoint復帰',z.load(initial)==0 and z.save()==initial)
 ck('固定identity',s.identity()==0)
 for key,val in [('a',b'wrong'),('w',b'wrong'),('b',b'wrong'),('l',b'wrong')]:ck('誤identity '+key,s.identity(**{key:val})!=0)
 ck('範囲外座標拒否無変更',s.decide(0,(-50,0),(300,0),w,d,g)[0]!=0 and s.save()==initial)
 ck('格子外座標拒否無変更',s.decide(0,(1,0),(300,0),w,d,g)[0]!=0 and s.save()==initial)
 ck('解像度違い拒否',s.decide(0,(0,0),(300,0),w,d,g,res=40)[0]!=0 and s.save()==initial)
 bad=g.copy();bad[3]=4;ck('不正観察値拒否',s.decide(0,(0,0),(300,0),w,d,bad)[0]!=0 and s.save()==initial)
 rc,dr=s.decide(0,(0,0),(300,0),w,d,g);ck('初回直線候補',rc==0 and dr==(1,0));pending=s.save()
 ck('同一要請再送無変更',s.decide(0,(0,0),(300,0),w,d,g)==(0,dr) and s.save()==pending)
 ck('保留時刻競合拒否',s.decide(1,(0,0),(300,0),w,d,g)[0]!=0 and s.save()==pending)
 bad=g.copy();bad[-1]=1;ck('保留時の別map拒否',s.decide(0,(0,0),(300,0),w,d,bad)[0]!=0 and s.save()==pending)
 ck('保留checkpoint復帰',z.load(pending)==0 and z.save()==pending and z.decide(0,(0,0),(300,0),w,d,g)==(0,dr))
 ck('異方向feedback拒否',s.feedback(0,(0,1),0,0)!=0 and s.save()==pending)
 ck('歩幅外feedback拒否',s.feedback(0,dr,1,51)!=0 and s.save()==pending)
 ck('変位未成立で進捗を主張するfeedback拒否',s.feedback(0,dr,0,50)!=0 and s.save()==pending)
 ck('実際の方向阻止を受付',s.feedback(0,dr,0,0)==0)
 after=s.save()
 ck('同結果再送無変更',s.feedback(0,dr,0,0)==0 and s.save()==after)
 ck('異結果拒否無変更',s.feedback(0,dr,1,50)!=0 and s.save()==after)
 ck('旧時刻再実行拒否',s.decide(0,(0,0),(300,0),w,d,g)[0]!=0 and s.save()==after)
 ck('保留復帰から同結果',z.feedback(0,dr,0,0)==0 and z.save()==after)
 rc,dr2=s.decide(1,(0,0),(300,0),w,d,g);ck('阻止から異方向へ再計画',rc==0 and dr2!=(1,0))
 ck('再計画統計',s.stats()[0]==2 and s.stats()[4]==1)
 ck('未成立再送は再学習しない',s.feedback(0,dr,0,0)==0 and s.decide(1,(0,0),(300,0),w,d,g)==(0,dr2))
 ck('地図変化後再試行準備',s.feedback(1,dr2,0,0)==0)
 g2=g.copy();g2[-1]=1
 rc,dr3=s.decide(2,(0,0),(300,0),w,d,g2)
 ck('無関係map変化が過去阻止辺を忘れさせない',rc==0 and dr3==(0,0))
 s.feedback(2,dr3,1,0)
 g3=g2.copy();g3[1]=2
 rc,dr4=s.decide(3,(0,0),(300,0),w,d,g3)
 ck('阻止端点に新観測があれば再検討',rc==0 and dr4==(1,0))
 ck('確定前snapshot完全再現',z.load(s.save())==0 and z.save()==s.save())
 corrupt=bytearray(z.save());corrupt[-10]^=1;old=z.save()
 ck('改変checksum拒否無変更',z.load(bytes(corrupt))!=0 and z.save()==old)
 ck('短いデータ拒否無変更',z.load(old[:-1])!=0 and z.save()==old)
 s.close();z.close()
 # Matched independent route oracle. Same deterministic maps, 30 known +30 mixed.
 refs=[]
 for mode in ('known','partial'):
  for seed in range(30):
   rg=random.Random(1100+seed);w,d=19,13;start=(0,0);goal=(18,12);g=[]
   for _ in range(w*d):
    r=rg.random();g.append(1 if r<.27 else (2 if mode=='partial' and r<.55 else 0))
   g[0]=g[-1]=0
   ref,expanded=dijkstra(w,d,g,start,goal)
   ans=route(a,w,d,g,start,goal)
   ck('Dijkstra独立最適コスト '+mode+' '+str(seed),ans['cost']==ref,{'reference_cost':ref,'actual_cost':ans['cost']})
   if ans['reached']:
    ck('成功経路の同map cache '+mode+' '+str(seed),ans['stats'][0]==1 and ans['stats'][1]==len(ans['rows'])-1)
   refs.append({'mode':mode,'seed':seed,'reference_cost':ref,'reference_expanded':expanded,'actual':{k:v for k,v in ans.items() if k!='rows'}})
 # Explicit barrier route and dynamic changes; no authored waypoint.
 w,d=11,9;start=(1,4);goal=(9,4);g=[0]*(w*d)
 for zz in range(1,8):g[zz*w+5]=1
 barrier=route(a,w,d,g,start,goal)
 ck('端回り迂回経路自動成立',barrier['reached'] and barrier['cost']==16)
 ck('途中保存再開、全追跡一致',route(a,w,d,g,start,goal,split=5)==barrier)
 # Unknowns are optimistic, penalized. Same observations yield same proposals
 # irrespective of external hidden ground truth (which is not supplied to API).
 g=[0]*(w*d);g[4*w+5]=2;s1=a.state();s2=a.state()
 hiddenA=list(g);hiddenB=list(g);hiddenA[4*w+5]=1;hiddenB[4*w+5]=0
 ck('隠された真値を観測と区別',hiddenA!=hiddenB and s1.decide(0,(50,200),(450,200),w,d,g)==s2.decide(0,(50,200),(450,200),w,d,g) and s1.save()==s2.save())
 unanticipated=route(a,w,d,[0]*(w*d),start,goal,unexpected=(((4,4),(5,4)),))
 ck('観測外の実阻止、別経路へ再計画',unanticipated['reached'] and unanticipated['blocked']==1 and unanticipated['stats'][4]==1 and unanticipated['stats'][0]==2)
 g=[0]*(w*d)
 for zz in range(d):g[zz*w+5]=1
 no=route(a,w,d,g,start,goal)
 ck('閉塞でWAIT、到達と混同しない',not no['reached'] and no['rows'][-1]['direction']==(0,0) and no['stats'][5]==1)
 # Changed occupancy on cached upcoming edge invalidates. 
 g=[0]*(w*d);s=a.state();rc,dr=s.decide(0,(50,200),(450,200),w,d,g);s.feedback(0,dr,1,50);g[4*w+3]=1
 rc,changed=s.decide(1,(100,200),(450,200),w,d,g)
 ck('観測地図の動的変化でキャッシュ無効・経路更新',rc==0 and changed!=(1,0) and s.stats()[0]==2 and s.stats()[3]>=1)
 jwrite(out/'REFERENCE-MATCHED.json',refs)
 jwrite(out/'ROUTE-CONTROLS.json',{'barrier':barrier,'unexpected':unanticipated,'no_route':no})
 result={'scope':'synthetic maps, independently computed Dijkstra; not W142 results','pass':sum(x['pass'] for x in tests),'fail':sum(not x['pass'] for x in tests),'tests':tests}
 jwrite(out/'TEST-RESULTS.json',result)
 print(json.dumps({'pass':result['pass'],'fail':result['fail'],'failed':[x for x in tests if not x['pass']]},ensure_ascii=False))
 return int(result['fail']>0)
if __name__=='__main__':raise SystemExit(main())
