"""Independent execution of actual D native observations and actual movement results.
Check native grid bytes, known scope, C ABI snapshot exact, reverse Dijkstra optimality.
"""
import argparse,hashlib,heapq,json,pathlib
from verify_route import API,sha,jwrite
HERE=pathlib.Path(__file__).resolve().parent
DIR=((1,0),(-1,0),(0,1),(0,-1))
INF=10**9
def man(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
def adj(width,depth,idx,dir):
 x=idx%width+DIR[dir][0];z=idx//width+DIR[dir][1]
 return z*width+x if 0<=x<width and 0<=z<depth else -1
def posidx(p,origin,w,d):
 x,z=(p[0]-origin[0]),(p[1]-origin[1])
 if x<0 or z<0 or x%50 or z%50 or x//50>=w or z//50>=d:return -1
 return z//50*w+x//50
def reverse_dijkstra(w,d,cells,target,failed):
 dist=[INF]*(w*d)
 if cells[target]==1:return dist,0
 dist[target]=0;q=[(0,target)];expanded=0
 while q:
  cost,v=heapq.heappop(q)
  if cost!=dist[v]:continue
  expanded+=1
  for direction in range(4):
   u=adj(w,d,v,direction)
   if u<0 or cells[u]==1:continue
   opposite=direction^1
   if (u,opposite) in failed:continue
   value=cost+(4 if cells[v]==2 else 1)
   if value<dist[u]:dist[u]=value;heapq.heappush(q,(value,u))
 return dist,expanded
def audit(directory,lib):
 trace=directory/'trace.jsonl';raw=trace.read_bytes();rows=[json.loads(x) for x in raw.splitlines() if x]
 gd=directory/'grids';meta=json.load(open(gd/'meta.json'));w=meta['width'];d=meta['depth'];origin=(meta['origin_x'],meta['origin_z'])
 a=API(lib);s=a.state();lastmodel=sha(s.save());previous=None;prevgrid=None;prevhash=None;failed=set();gridcache={};oracle_cache={};tests=0;failures=[]
 decisions=0;moves=0;wait=0;blocked=0;opt=0;targets=set();arrival=None;steps=[]
 def ck(ok,n,t):
  nonlocal tests
  tests+=1
  if not ok:failures.append([t,n])
 for row in rows:
  e=row.get('route')
  if not e:previous=row['player'];continue
  tick=e['tick'];target=tuple(e['target']);cur=row['player'];direction=tuple(e['direction']);comm=e['committed'];progress=e['progress_mm'];key=e['grid_hash'];decisions+=1;targets.add(target)
  if previous is None:raise ValueError('no initial pose')
  if key not in gridcache:gridcache[key]=(gd/(key+'.bin')).read_bytes()
  cells=gridcache[key]
  ck(len(cells)==w*d and sha(cells)==key and all(x<=2 for x in cells),'grid byte/hash/shape',tick)
  si=posidx(previous,origin,w,d);ti=posidx(target,origin,w,d)
  ck(si>=0 and ti>=0,'known lattice',tick)
  if si<0 or ti<0:break
  if prevgrid is not None and prevhash!=key:
   failed={(u,di) for u,di in failed if prevgrid[u]==cells[u] and adj(w,d,u,di)>=0 and prevgrid[adj(w,d,u,di)]==cells[adj(w,d,u,di)]}
  oracle_key=(key,ti,tuple(sorted(failed)))
  if oracle_key not in oracle_cache:oracle_cache[oracle_key]=reverse_dijkstra(w,d,cells,ti,failed)
  distances,expanded=oracle_cache[oracle_key]
  ck(sha(s.save())==lastmodel==e['model_before'],'before model sha',tick)
  rc,p=s.decide(tick,previous,target,w,d,cells,origin,meta['resolution_mm'])
  ck(rc==0 and p==direction,'actual proposal re-execution equality',tick)
  if direction==(0,0):
   optimal=(si==ti or distances[si]>=INF)
   wait+=1
  else:
   di=DIR.index(direction);nxt=adj(w,d,si,di)
   optimal=(nxt>=0 and cells[nxt]!=1 and (si,di) not in failed and distances[si]<INF and distances[si]==distances[nxt]+(4 if cells[nxt]==2 else 1))
   if comm:moves+=1
   else:blocked+=1;failed.add((si,di))
  ck(optimal,'independent weighted reverse-Dijkstra optimal next step',tick);opt+=optimal
  ck(row['tick']==tick+1==row['physics_tick'],'same authority/physics tick',tick)
  ck(progress==man(previous,target)-man(cur,target),'independent actual progress',tick)
  ck(comm==int(direction==(0,0) or cur!=previous),'actual displacement commitment',tick)
  ck(man(previous,cur)<=50,'max allowed physical step',tick)
  ck(s.feedback(tick,direction,comm,progress)==0,'independent actual feedback',tick)
  after=sha(s.save());ck(after==e['model_after'],'after model sha',tick);lastmodel=after
  if tuple(cur)==target and arrival is None:arrival=row['tick']
  steps.append({'tick':tick,'before':previous,'after':cur,'direction':direction,'grid_hash':key,'committed':comm,'progress_mm':progress,'optimal_remaining_cost':None if distances[si]>=INF else distances[si]})
  previous=cur;prevgrid=cells;prevhash=key
 ck(s.save()==(directory/'route.bin').read_bytes(),'final route checkpoint bytes',-1)
 ck(len(targets)==1,'single target, no authored intermediate waypoint',-1)
 return {'scope':'actual W142 candidate known surveyed bounded fixture occupancy; no LOS/fog-of-war claim','trace_sha256':sha(raw),'route_sha256':sha((directory/'route.bin').read_bytes()),'meta':meta,'unique_grid_bytes':len(gridcache),'unique_reverse_oracle_states':len(oracle_cache),'decisions':decisions,'moves':moves,'blocked':blocked,'wait':wait,'optimal_direction_or_proper_wait':opt,'targets':[list(x) for x in sorted(targets)],'first_arrival_tick':arrival,'final_player':rows[-1]['player'],'stats':s.stats(),'checks':tests,'failures':failures,'steps':steps}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--directory',type=pathlib.Path,required=True);p.add_argument('--lib',type=pathlib.Path,default=HERE/'liblivs_route.so');p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
 r=audit(a.directory,a.lib);jwrite(a.out,r);print(json.dumps({k:v for k,v in r.items() if k!='steps'},ensure_ascii=False));raise SystemExit(bool(r['failures']))
