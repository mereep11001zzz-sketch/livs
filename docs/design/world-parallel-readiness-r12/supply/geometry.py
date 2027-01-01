from pathlib import Path
import csv,json,math,hashlib,os
import numpy as np
D=Path(__file__).resolve().parent;R=D.parents[1];P11=R/'parallel-r11/supply'
if os.environ.get('R12_OUTPUT'):D=Path(os.environ['R12_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def J(p):return json.loads(p.read_text())
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
lock=[]
for n in ('source-lock.json','wet-grid-cells.tsv','wet-grid-edges.tsv','NETWORK-AUDIT.json','route-monthly.tsv','R10-R11-COMPARISON.json','SCENARIO-COMPARISON.json','CLOSED-COMPONENT-INDEPENDENT-CHECKS.tsv','HYDRAULIC-CONTROLS.json'):
 p=P11/n;assert H(p)==next(x['sha256'] for x in J(P11/'TRACK-MANIFEST.json')['files'] if x['path']==n);lock.append(dict(path=str(p.relative_to(R)),sha256=H(p),bytes=p.stat().st_size))
for x in J(P11/'source-lock.json'):
 p=R/x['path'];assert H(p)==x['sha256'];lock.append(x)
dump('source-lock.json',lock)
src=np.load(R/'parallel-r03/supply/sources/N08-geography-design-r02.npz');z=src['z'].astype(float);land=src['land'];Hh,W=z.shape
# True supplied raster centers kept; corner is arithmetic mean of adjacent land centers only.
# At land/sea border or incomplete stencil, record uncertainty: no interpolation through unmeasured seabed.
from functools import lru_cache
@lru_cache(None)
def corner(y,x):
 vals=[z[r,c%W] for r in (y-1,y) if 0<=r<Hh for c in (x-1,x) if land[r,c%W]]
 if not vals:raise ValueError('corner with no land')
 return float(np.mean(vals)),len(vals),float(min(vals)),float(max(vals))
def tri(h,p,A):
 a,b,c=sorted(p)
 if h<=a:return 0.,0.
 if h>=c:return A*(h-(a+b+c)/3),A
 if h<=b and b>a:
  d=h-a;return A*d**3/(3*(b-a)*(c-a)),A*d*d/((b-a)*(c-a))
 vb=A*(b-a)**2/(3*(c-a)) if b>a else 0.
 return vb+A*(h-b)-A*((c-b)**3-(c-h)**3)/(3*(c-a)*(c-b)),A*(1-(c-h)**2/((c-a)*(c-b)))
def cell_va(h,p,A):
 va=[tri(h,(p[0],p[i],p[i%4+1]),A/4) for i in range(1,5)]
 return sum(x[0] for x in va),sum(x[1] for x in va)
# Independent geometric clipping polygon in planar normalized local cell coordinates.
def cliptri(h,vertices,A):
 if h<=min(v[2] for v in vertices):return 0.,0.
 poly=[]
 for i,v in enumerate(vertices):
  w=vertices[(i+1)%len(vertices)]
  if v[2]<=h:poly.append(v)
  if (v[2]<=h)!=(w[2]<=h):
   t=(h-v[2])/(w[2]-v[2]);poly.append((v[0]+t*(w[0]-v[0]),v[1]+t*(w[1]-v[1]),h))
 if len(poly)<3:return 0.,0.
 vol=area=0.
 for i in range(1,len(poly)-1):
  a,b,c=poly[0],poly[i],poly[i+1];t=abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2*A
  area+=t;vol+=t*(h-(a[2]+b[2]+c[2])/3)
 return vol,area
def geom(h,p,A):
 xy=[(.5,.5),(0,0),(1,0),(1,1),(0,1)]
 vv=[(*q,zz) for q,zz in zip(xy,p)]
 y=[cliptri(h,[vv[0],vv[i],vv[i%4+1]],A) for i in range(1,5)]
 return sum(x[0] for x in y),sum(x[1] for x in y)
controls=[]
for p in ([0.,0.,0.,0.,0.],[2.,0.,1.,3.,4.],[0.,0.,2.,2.,0.],[2.,2.,2.,0.,0.]):
 for h in np.linspace(min(p)-1,max(p)+1,9):
  a,b=cell_va(float(h),p,1.);c,d=geom(float(h),p,1.)
  # At exact flat elevation, convention area at zero depth is dry; clip gives area on plane.
  if h in p and (a==c==0):d=b
  controls.append(dict(surface=list(p),h=float(h),volume_error=abs(a-c),area_error=abs(b-d),passed=abs(a-c)<1e-12 and abs(b-d)<1e-12))
assert all(x['passed'] for x in controls)
dump('GEOMETRY-CONTROLS.json',controls)
cells=T(P11/'wet-grid-cells.tsv');edges=T(P11/'wet-grid-edges.tsv');groups=list(dict.fromkeys(x['group'] for x in cells))
cellrows=[];edgerows=[];audit=[]
for name in groups:
 nd=sorted([x for x in cells if x['group']==name],key=lambda x:int(x['index']));e=[x for x in edges if x['group']==name]
 raw=(P11/f'{name}-D4-w10.tsv').read_text().splitlines();nn,_,_=raw[0].split();n=int(nn);assert n==len(nd)
 node=[];corners=[];maxverr=maxaerr=maxinterp=0.;missing=0
 for i,x in enumerate(nd):
  k=int(x['cell_id']);y,c=divmod(k,W);zz=float(x['z_m']);assert z[y,c]==zz and land[y,c];A=float(x['area_m2'])
  # NW,NE,SE,SW shared corners, fixed southward row orientation.
  co=[corner(y,c),corner(y,c+1),corner(y+1,c+1),corner(y+1,c)]
  p=[zz]+[v[0] for v in co];corners.append(p);missing+=sum(v[1]<4 for v in co)
  levels=sorted(set(p));hs=sorted(set([*levels,*[a+(b-a)*q/4 for a,b in zip(levels,levels[1:]) for q in (1,2,3)]]))
  curve=[(h,*cell_va(h,p,A)) for h in hs]
  # All nonzero intervals positive volume; exact planar-triangle geometric integration at midpoints.
  assert all(curve[j+1][1]>curve[j][1] for j in range(len(curve)-1))
  for h in [p[0]-.17,p[0]+.37,min(p)+.25*(max(p)-min(p)),max(p)+1]:
   aa,bb=cell_va(h,p,A);cc,dd=geom(h,p,A)
   if h in p and aa==cc==0:dd=bb
   maxverr=max(maxverr,abs(aa-cc)/max(1,abs(aa),A));maxaerr=max(maxaerr,abs(bb-dd)/A)
  for (ha,va,_),(hb,vb,_) in zip(curve,curve[1:]):
   vm=cell_va((ha+hb)/2,p,A)[0];maxinterp=max(maxinterp,abs(vm-(va+vb)/2)/max(1,A*(hb-ha)))
  orig=[float(t) for t in raw[1+i].split()];assert orig[0]==zz and orig[1]==A
  node.append(dict(i=i,raw=orig,curve=curve))
  cellrows.append(dict(group=name,index=i,cell_id=k,center_z_m=zz,NW_m=p[1],NE_m=p[2],SE_m=p[3],SW_m=p[4],NW_samples=co[0][1],NE_samples=co[1][1],SE_samples=co[2][1],SW_samples=co[3][1],min_subcell_z_m=min(p),max_subcell_z_m=max(p),stage_points=len(curve),area_m2=A,actual_qualified=False))
 for x in e:
  aa,bb=int(x['a']),int(x['b']);ka,kb=int(x['cell_a']),int(x['cell_b']);ra,ca=divmod(ka,W);rb,cb=divmod(kb,W)
  dr=rb-ra;dc=(cb-ca+W//2)%W-W//2
  if dr==0:vv=[corner(ra,ca+(dc>0))[0],corner(ra+1,ca+(dc>0))[0]]
  elif dc==0:vv=[corner(ra+(dr>0),ca)[0],corner(ra+(dr>0),ca+1)[0]]
  else:vv=[corner(ra+(dr>0),ca+(dc>0))[0]]*2
  edgerows.append(dict(group=name,a=aa,b=bb,cell_a=ka,cell_b=kb,diagonal=int(x['diagonal']),R11_crest_m=float(x['candidate_crest_m']),candidate_face_low_m=min(vv),candidate_face_mid_m=sum(vv)/2,candidate_face_high_m=max(vv),prior_block_direction=int(x['prior_block_direction']),actual_qualified=False))
 ee=[x for x in edgerows if x['group']==name]
 for conn,mode in [(4,'flat'),(4,'mid'),(4,'low'),(4,'high'),(8,'mid')]:
  sub=[x for x in ee if conn==8 or not x['diagonal']]
  ip=D/f'{name}-D{conn}-{mode}.tsv'
  with ip.open('w') as f:
   f.write(f'{n} {len(sub)} 10\n')
   for t in node:
    orig=t['raw'];curve=[(orig[0],0.,0.)] if mode=='flat' else t['curve']
    f.write(' '.join(f'{v:.17g}' for v in [*orig[:5],len(curve),*[val for h,V,A in curve for val in (h,V)],*orig[5:]])+'\n')
   for x in sub:
    h=x['R11_crest_m'] if mode=='flat' else x[f'candidate_face_{mode}_m']
    f.write(' '.join(f'{v:.17g}' for v in [x['a'],x['b'],h,10/math.sqrt(2) if x['diagonal'] else 10,x['diagonal'],x['prior_block_direction']])+'\n')
 audit.append(dict(group=name,fine_cells=n,raw_centers_exact=n,corner_partial_count=missing,max_triangle_volume_reference_relative=maxverr,max_triangle_area_reference_relative=maxaerr,max_interpolation_midpoint_depth_scaled_error=maxinterp,actual_qualified=False))
write('subcell-geometry.tsv',cellrows);write('face-crests.tsv',edgerows);dump('GEOMETRY-AUDIT.json',audit)
