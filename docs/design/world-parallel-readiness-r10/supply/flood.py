"""Frozen DEM D8 minimax spill candidates, independent union-find threshold checks."""
from pathlib import Path
import csv,json,math,hashlib,heapq,os
import numpy as np
from collections import defaultdict
D=Path(__file__).resolve().parent;R=D.parents[1];P=R/'parallel-r03';Q=R/'parallel-r04';R2=R/'parallel-r02';P6=R/'parallel-r06';P7=R/'parallel-r07/supply';P9=R/'parallel-r09/supply'
if os.environ.get('R10_OUTPUT'):D=Path(os.environ['R10_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def J(p):return json.loads(p.read_text())
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
lock=[]
for n in ('source-lock.json','terrain-edges.tsv','TERRAIN-AUDIT.json','route-monthly.tsv','cell-runoff.tsv','spill-head-diagnostic.tsv','ROUTE-CONVERGENCE.json','N03-CAPACITY-SENSITIVITY.json'):
 p=P9/n;assert H(p)==next(x['sha256'] for x in J(P9/'TRACK-MANIFEST.json')['files'] if x['path']==n);lock.append(dict(path=str(p.relative_to(R)),sha256=H(p),bytes=p.stat().st_size))
for x in J(P9/'source-lock.json'):
 p=R/x['path'];assert H(p)==x['sha256'];lock.append(x)
dump('source-lock.json',lock)
src=(P7/'run.py').read_text();exec(src[src.index("g=np.load(P/'supply/sources/"):src.index("F=c['fields']")])
z=g['z'].ravel().astype(np.int32);lake=g['lake'].ravel();area=4*math.pi*(1250000.)**2/N
def adjacent(ids):
 look={k:i for i,k in enumerate(ids)};a=[]
 for k in ids:
  row,col=divmod(k,W)
  a.append(sorted({look[p] for di in (-1,0,1) for dj in (-1,0,1) if di or dj if 0<=row+di<1500 for p in [(row+di)*W+(col+dj)%W] if p in look}))
 return a
def flood(v,adj,seeds):
 n=len(v);h=[math.inf]*n;pr=[-1]*n;heap=[]
 for i in sorted(seeds):h[i]=int(v[i]);heapq.heappush(heap,(h[i],i))
 while heap:
  e,a=heapq.heappop(heap)
  if e!=h[a]:continue
  for b in adj[a]:
   e2=max(e,int(v[b]))
   if e2<h[b]:h[b]=e2;pr[b]=a;heapq.heappush(heap,(e2,b))
 return h,pr
def independent(v,adj,seeds):
 # Activate cells in ascending raw elevation; union components. When a connected component first
 # touches an open seed, its inactive-to-outlet members have independently established minimax level.
 n=len(v);p=list(range(n));size=[1]*n;active=[False]*n;opened=[False]*n;pending=[[] for i in range(n)];ans=[math.inf]*n
 def root(a):
  while p[a]!=a:p[a]=p[p[a]];a=p[a]
  return a
 def flush(a,e):
  if opened[a]:
   for x in pending[a]:ans[x]=e
   pending[a]=[]
 def union(a,b,e):
  a,b=root(a),root(b)
  if a==b:return
  if size[a]<size[b]:a,b=b,a
  p[b]=a;size[a]+=size[b];opened[a]|=opened[b];pending[a].extend(pending[b]);pending[b]=[];flush(a,e)
 for i in sorted(range(n),key=lambda j:(v[j],j)):
  e=int(v[i]);active[i]=True;opened[i]=i in seeds;pending[i]=[i];flush(i,e)
  for j in adj[i]:
   if active[j]:union(i,j,e)
 return ans
def dist(i,j):
 phi=np.arcsin(np.clip(1-2*(np.array([i//W,j//W])+.5)/1500,-1,1));dl=2*np.pi*(j%W-i%W)/W
 h=np.sin((phi[1]-phi[0])/2)**2+np.cos(phi[0])*np.cos(phi[1])*np.sin(dl/2)**2
 return float(2*1250000*np.arcsin(np.sqrt(np.clip(h,0,1))))
def components(v,h,adj,seeds):
 # All equal minimax neighbors are same candidate water-surface plateau; no double storage.
 n=len(v);owner=[-1]*n;parts=[]
 for a in range(n):
  if owner[a]>=0:continue
  i=len(parts);owner[a]=i;stack=[a];part=[]
  while stack:
   b=stack.pop();part.append(b)
   for j in adj[b]:
    if owner[j]<0 and h[j]==h[b]:owner[j]=i;stack.append(j)
  parts.append(sorted(part))
 return parts,owner
def curve(v,part,spill,cellarea):
 # Exact piecewise-constant raster hypsometry; no DEM coordinate is changed.
 levels=sorted(set(int(v[i]) for i in part)|{int(spill)})
 points=[]
 for e in levels:
  vol=sum(max(0,e-int(v[i]))*cellarea for i in part)
  wetted=sum(int(v[i])<=e for i in part)*cellarea
  points.append((e,float(vol),float(wetted)))
 return points
controls=[]
def ctrl(name,v,adj,seeds,ref):
 a,_=flood(v,adj,seeds);b=independent(v,adj,seeds);passed=a==b==ref
 controls.append(dict(name=name,observed=[None if x==math.inf else x for x in a],reference=[None if x==math.inf else x for x in ref],passed=passed));assert passed
# Outlet 0, saddle 3, depressed floor 0 -> 3m head, not a fake downward raw edge.
ctrl('bowl known spill',[0,3,0],[[1],[0,2],[1]],{0},[0,3,3])
ctrl('closed component remains unresolved',[0,1,0],[[1],[0],[]],{0},[0,1,math.inf])
ctrl('lower adjacent spill preferred',[0,5,1,2],[[1,3],[0,2],[1,3],[0,2]],{0},[0,5,2,2])
cp=curve([3,0,1],[0,1,2],3,2.0); assert cp[-1][1]==10.0
controls.append(dict(name='raster basin hypsometry',observed_capacity_m3=cp[-1][1],reference_capacity_m3=10.0,passed=True))
cells=[];records=[];routing={};summary=[]
runoff=T(P9/'cell-runoff.tsv')
for name,ss in groups.items():
 print(name,flush=True);ids=sorted(ss);v=z[ids];a=adjacent(ids);seeds={i for i,k in enumerate(ids) if int(nx[k]) not in ss}
 h,pr=flood(v,a,seeds);ind=independent(v,a,seeds);assert h==ind
 parts,owner=components(v,h,a,seeds);nodes=[];unresolved=0
 coarse=[(k//W//10)*300+(k%W//10) for k in ids];mvals=[]
 for m in range(1,13):
  vals={int(r['coarse_id']):float(r['runoff_mm']) for r in runoff if r['group']==name and int(r['month'])==m}
  mvals.append(np.array([vals[x]*area/1000 for x in coarse]))
 mvals=np.array(mvals)
 for i,part in enumerate(parts):
  spill=h[part[0]]
  if spill==math.inf:
   unresolved+=len(part);raise RuntimeError(('closed candidate component',name,i,'not admitted'))
  cap=sum(max(0,spill-int(v[j]))*area for j in part)
  pts=curve(v,part,spill,area)
  assert abs(cap-pts[-1][1])<1e-6
  exits=[];higher=[]
  for j in part:
   if j in seeds:exits.append(dict(to=-1,from_id=ids[j],to_id=-1,grade=None,length_m=None))
   for k in a[j]:
    if owner[k]==i:continue
    if h[k]<spill:
     length=dist(ids[j],ids[k]);exits.append(dict(to=owner[k],from_id=ids[j],to_id=ids[k],grade=float((spill-h[k])/length),length_m=length))
    elif h[k]>spill:higher.append(float(h[k]-spill))
  assert exits
  # Boundary seeds are kept as candidate checkpoints. Adjacent lower crest selection is diagnostic.
  ranked=sorted(exits,key=lambda e:(0 if e['to']==-1 else 1,-(e['grade'] or 0.),e['from_id'],e['to_id']))
  prim=ranked[0];alt=sorted(exits,key=lambda e:(0 if e['to']==-1 else 1,e['from_id'],e['to_id']))[0]
  kind='weir' if cap>0 or len(part)>1 else ('boundary' if prim['to']==-1 else 'reach')
  m=mvals[:,part].sum(axis=1)
  nodes.append(dict(id=i,spill_m=int(spill),capacity_m3=float(cap),area_m2=len(part)*area,kind=kind,primary=prim,alternate=alt,spill_exit_count=len(exits),distinct_exit_targets=len(set(e['to'] for e in exits)),next_higher_spill_gap_m=min(higher) if higher else None,stage_curve=pts,month_input_m3=m.tolist()))
  records.append(dict(group=name,plateau_id=i,cell_count=len(part),filled_cells=sum(spill>int(v[j]) for j in part),raw_min_m=int(min(v[part])),spill_elevation_m=int(spill),capacity_m3=float(cap),area_m2=len(part)*area,kind=kind,exit_count=len(exits),distinct_exit_targets=len(set(e['to'] for e in exits)),primary_from=prim['from_id'],primary_to=prim['to_id'],alternate_from=alt['from_id'],alternate_to=alt['to_id'],actual_qualified=False))
  for j in part:
   cells.append(dict(group=name,cell_id=ids[j],raw_z_m=int(v[j]),candidate_spill_m=int(h[j]),fill_depth_m=int(h[j]-v[j]),lake_id=int(lake[ids[j]]),plateau_id=i,original_downstream=int(nx[ids[j]]),primary_flood_parent=ids[pr[j]] if pr[j]>=0 else -1,seed=j in seeds,independent_match=True,actual_qualified=False))
 routing[name]=nodes
 summary.append(dict(group=name,fine_cells=len(ids),open_seeds=len(seeds),independent_exact=sum(a==b for a,b in zip(h,ind)),closed_cells=unresolved,plateaus=len( parts),depression_plateaus=sum(x['capacity_m3']>0 for x in nodes),flat_weir_plateaus=sum(x['kind']=='weir' and x['capacity_m3']==0 for x in nodes),filled_cells=sum(h0>v0 for h0,v0 in zip(h,v)).item(),max_fill_depth_m=int(max(h0-v0 for h0,v0 in zip(h,v))),candidate_raster_capacity_m3=sum(x['capacity_m3'] for x in nodes),ambiguous_target_plateaus=sum(x['distinct_exit_targets']>1 for x in nodes),actual_qualified=False))
write('cell-spill.tsv',cells);write('plateau-storage.tsv',records);dump('FLOOD-GEOMETRY.json',routing);dump('FLOOD-SUMMARY.json',summary);dump('FLOOD-CONTROLS.json',controls)
