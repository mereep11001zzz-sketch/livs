from pathlib import Path
import numpy as np,csv,json,hashlib,os,heapq
from collections import deque
from scipy.ndimage import label
D=Path(os.environ.get('R17_OUTPUT',Path(__file__).resolve().parent));D.mkdir(exist_ok=True,parents=True)
R=Path(__file__).resolve().parents[2];P=R/'parallel-r16/supply'
def J(p):return json.loads(p.read_text())
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def lock():
 names=['TRACK-SUMMARY.json','TOPOLOGY-NEGATIVE.json','HIDDEN-ANCHORS.json','HIDDEN-DYNAMIC-COMPARISON.tsv','MERGED-BASIN-NEGATIVE.json','SOURCE-TO-SUPPLY.json','SOURCE-DENIAL-CONTROLS.json','model.py','TRACK-MANIFEST.json']
 md={x['path']:x['sha256'] for x in J(P/'TRACK-MANIFEST.json')['files']};rows=[]
 for n in names:
  p=P/n;h=H(p)
  if n!='TRACK-MANIFEST.json':assert h==md[n]
  rows.append(dict(path=str(p.relative_to(R)),sha256=h,bytes=p.stat().st_size))
 dump('source-lock.json',rows)
def dirs(conn):
 return [(-1,0),(0,-1),(0,1),(1,0)]+([(-1,-1),(-1,1),(1,-1),(1,1)] if conn==8 else [])
def neighbors(i,shape,conn):
 y,x=divmod(i,shape[1])
 for dy,dx in dirs(conn):
  yy=y+dy;xx=x+dx
  if 0<=yy<shape[0] and 0<=xx<shape[1]:yield yy*shape[1]+xx
def plateau_route(z,conn=4,tie='min'):
 # Process exact equal-elevation connected plateaus in increasing height.
 # Lower-neighbor labels are established. Multi-source shortest path over each plateau
 # with all equally short destination labels tracked. Ties retain uncertainty; choice only partitions storage.
 z=np.asarray(z,float);flat=z.ravel();N=len(flat);seen=np.zeros(N,bool);out=np.full(N,-1,int);roots=[];amb=np.zeros(N,bool);events=[];possible=[set() for _ in range(N)]
 for start in np.argsort(flat,kind='stable'):
  start=int(start)
  if seen[start]:continue
  lev=flat[start];q=deque([start]);seen[start]=True;cells=[]
  while q:
   i=q.popleft();cells.append(i)
   for j in neighbors(i,z.shape,conn):
    if flat[j]==lev and not seen[j]:seen[j]=True;q.append(j)
  options={i:{} for i in cells};queue=deque()
  for i in cells:
   for j in neighbors(i,z.shape,conn):
    if flat[j]<lev:
     assert out[j]>=0
     candidates=possible[j] # preserve equal-distance uncertainty from lower plateaus
     for k in candidates:
      if k not in options[i]:options[i][k]=0;queue.append((i,k))
  if not queue:
   root=min(cells);roots.append(root);idx=len(roots)-1
   out[cells]=idx
   for i in cells:possible[i]={idx}
   events.append(dict(level=float(lev),cells=len(cells),lower_labels=0,tied_cells=0,new_basin=True));continue
  # Distances independent for every possible lower label in this plateau.
  while queue:
   i,k=queue.popleft();d=options[i][k]
   for j in neighbors(i,z.shape,conn):
    if j not in options:continue
    if k not in options[j] or d+1<options[j][k]:options[j][k]=d+1;queue.append((j,k))
  opts=set();tied=0
  for i in cells:
   m=min(options[i].values());c=sorted(k for k,v in options[i].items() if v==m)
   opts.update(options[i]);possible[i]=set(c);amb[i]=len(c)>1;tied+=int(amb[i]);out[i]=c[0] if tie=='min' else c[-1]
  events.append(dict(level=float(lev),cells=len(cells),lower_labels=len(opts),tied_cells=tied,new_basin=False))
 assert np.all(out>=0)
 return out.reshape(z.shape),roots,amb.reshape(z.shape),events
def faces(z,lab,width=1.):
 # Positive-width physical D4 only; D8 labels do not create diagonal channels.
 out={}
 for i in range(z.size):
  for j in neighbors(i,z.shape,4):
   a,b=sorted((int(lab.flat[i]),int(lab.flat[j])))
   if i<j and a!=b:out.setdefault((a,b),[]).append((max(float(z.flat[i]),float(z.flat[j])),width))
 return out
def merge_tree(z,conn):
 # Atomic activation of all cells at same elevation; then union positive-width D4 (or diagnostic D8).
 z=np.asarray(z);n=z.size;p=np.arange(n);sz=np.ones(n,int);active=np.zeros(n,bool);out=[];events=[];prev_count=0
 def find(i):
  while p[i]!=i:p[i]=p[p[i]];i=p[i]
  return i
 for h in np.unique(z):
  ids=np.flatnonzero(z.ravel()==h);active[ids]=True
  for i in ids:
   for j in neighbors(int(i),z.shape,conn):
    if active[j]:
     a,b=find(int(i)),find(j)
     if a!=b:
      if sz[a]<sz[b]:a,b=b,a
      p[b]=a;sz[a]+=sz[b]
  roots=sorted(set(find(int(i)) for i in np.flatnonzero(active)));counts=sorted(int(sz[i]) for i in roots)
  out.append(dict(level=float(h),wet_cells=int(active.sum()),components=len(roots),component_sizes=counts))
 return out
def fixtures():
 # R16 exact known flat negative + positive multibasin and diagonal topology controls.
 single=np.ones((5,5));single[2,4]=0.
 two=np.array([[3,3,3,3,3,3,3],[3,0,1,1,1,.2,3],[3,0,1,1,1,.2,3],[3,0,1,1,1,.2,3],[3,3,3,3,3,3,3]],float)
 terraced=np.array([[3,3,3,3,3,3,3,3,3],[3,0,1,1,1,2,.5,.5,3],[3,0,1,1,1,2,.5,.5,3],[3,0,1,1,1,2,1,1,3],[3,3,3,3,3,3,3,3,3]],float)
 diagonal=np.full((3,3),2.);diagonal[0,0]=diagonal[1,1]=0.
 flat=np.zeros((5,5))
 # three bowls at different sill heights; many same-height activations.
 three=np.array([[4,4,4,4,4,4,4,4,4],[4,0,1,1,.2,2,2,.4,4],[4,0,1,1,.2,2,2,.4,4],[4,0,1,1,.2,2,2,.4,4],[4,4,4,4,4,4,4,4,4]],float)
 drain=two.copy();drain[1:4,-1]=.2
 return dict(single_outlet=single,two_basin_flat_sill=two,terraced=terraced,diagonal=diagonal,flat=flat,three_basin_saddles=three,drain_split=drain)
if __name__=='__main__':
 lock();audit=[];trees=[];cases=[]
 for name,z in fixtures().items():
  for conn in (4,8):
   a,roots,amb,ev=plateau_route(z,conn,'min');b,roots2,amb2,ev2=plateau_route(z,conn,'max')
   assert roots==roots2 and np.array_equal(amb,amb2)
   fs=faces(z,a)
   audit.append(dict(case=name,connectivity=f'D{conn}',cells=z.size,basins=len(roots),plateau_events=len(ev),ambiguous_tie_cells=int(amb.sum()),alternative_partition_changed_cells=int((a!=b).sum()),physical_face_pairs=len(fs),root_ids=roots,actual_qualified=False))
   cases.append(dict(case=name,connectivity=f'D{conn}',z_m=z.tolist(),basin_ids_min=a.tolist(),basin_ids_max=b.tolist(),ambiguous_tie_mask=amb.tolist(),plateau_events=ev,physical_faces={str(k):v for k,v in fs.items()},actual_qualified=False))
   tr=merge_tree(z,conn);structure=np.ones((3,3),int) if conn==8 else np.array([[0,1,0],[1,1,1],[0,1,0]])
   for e in tr:
    wet=z<=e['level'];l,n=label(wet,structure);sizes=sorted(int((l==i).sum()) for i in range(1,n+1))
    assert n==e['components'] and sizes==e['component_sizes']
    before=np.nextafter(e['level'],-np.inf);lb,nb=label(z<=before,structure)
    trees.append(dict(case=name,connectivity=f'D{conn}',stage_m=e['level'],strict_before_components=nb,at_level_components=e['components'],wet_cells=e['wet_cells'],component_sizes=e['component_sizes'],independent_components=n,passed=True,actual_qualified=False))
 assert next(x for x in audit if x['case']=='single_outlet' and x['connectivity']=='D4')['basins']==1
 write('PLATEAU-AUDIT.tsv',audit);write('MERGE-EVENTS.tsv',trees);dump('PLATEAU-FIXTURES.json',cases)
