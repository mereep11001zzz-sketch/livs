import csv,heapq,math,json,collections as C
from pathlib import Path
import numpy as np
p=Path(__file__).resolve().parent;b=p.parent
def tab(f):return list(csv.DictReader(f.read_text(encoding='utf-8-sig').splitlines(),delimiter='\t'))
def save(f,r):
 with (p/f).open('w',encoding='utf-8',newline='') as z:
  q=csv.DictWriter(z,fieldnames=list(r[0]),delimiter='\t',lineterminator='\n');q.writeheader();q.writerows(r)
base=p/'terrain-base';h=np.fromfile(base/'Hstrict-z.bin','<i2');a=np.load(b/'livs-history-society-r05/geo-source/territory.npz')['territorial_index_candidate'].ravel();H,W=1500,3000;R=1250
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);ew=2*R*np.arcsin(np.cos(lat)*math.sin(math.pi/W));ns=R*np.abs(np.diff(lat))
g={x['country_id']:int(x['stable_grid_index']) for x in tab(b/'livs-history-society-r05/geo-177-crosswalk.tsv')}
paths=C.defaultdict(list)
for x in tab(p/'land-paths.tsv'):
 if x['profile']=='grade06' and x['id'].startswith('P14'):paths[x['id']].append(int(x['cell_id']))
def path_find(root,target,k,limit):
 d={root:0};par={};q=[(0,root)]
 while q:
  dd,u=heapq.heappop(q)
  if dd!=d[u]:continue
  if u==target:break
  y,x=divmod(u,W);nb=[y*W+(x+1)%W,y*W+(x-1)%W]+([u-W] if y else [])+([u+W] if y<H-1 else [])
  for v in nb:
   if a[v]!=k:continue
   yy=v//W;ds=ew[y] if yy==y else ns[min(y,yy)];gd=abs(int(h[v])-int(h[u]))/(ds*1000)
   if gd>limit:continue
   nd=dd+ds*(1+3*gd)
   if nd<d.get(v,float('inf')):d[v]=nd;par[v]=u;heapq.heappush(q,(nd,v))
 if target not in d:return []
 q=[target]
 while q[-1]!=root:q.append(par[q[-1]])
 return q[::-1]
res=[];out=[]
for id,q in sorted(paths.items()):
 c=id.split('-')[0];k=g[c];other=[int(a[x]) for x in q if a[x]!=k]
 for cap in [.06,.12]:
  v=path_find(q[0],q[-1],k,cap)
  dis=0.;maxg=0
  if v:
   assert all(a[x]==k for x in v)
   for u,w in zip(v,v[1:]):
    y=u//W;yy=w//W;ds=ew[y] if yy==y else ns[min(y,yy)];dis+=ds;maxg=max(maxg,abs(int(h[w])-int(h[u]))/(ds*1000))
   for n,x in enumerate(v):out.append(dict(id=id,profile=f'own_grade{int(cap*100)}',sequence=n,cell_id=x))
  res.append(dict(id=id,country_id=c,profile=f'own_grade{int(cap*100)}',original_grade6_path_foreign_cells=len(other),foreign_grid_codes=';'.join(map(str,sorted(set(other)))),own_route_found=bool(v),route_cells=len(v),geometric_distance_km=round(dis,5) if v else '',max_grade=round(maxg,6) if v else '',actual_road_verified=False))
save('domestic-5-country-route-comparison.tsv',res)
save('domestic-5-country-paths.tsv',out)
print(*res,sep='\n')
