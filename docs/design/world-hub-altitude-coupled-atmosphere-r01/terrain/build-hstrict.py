import numpy as np,json,pathlib,hashlib,sys
from scipy.spatial import cKDTree
from scipy.ndimage import maximum_filter
P=pathlib.Path('../w118-recovered/terrain-base');B=pathlib.Path('../w119-terrain-k5/work');H,W=1500,3000;R=1250000.
D,F=[np.fromfile(P/f'{n}-z.bin','i2').reshape(H,W) for n in ['D','F']];K=np.fromfile(B/'K.bin','i2').reshape(H,W);L=np.fromfile(B/'land.bin','u1').reshape(H,W).astype(bool);A=np.fromfile(B/'anchor.bin','u1').reshape(H,W).astype(bool)
sea=np.fromfile(P/'D-sea.bin','u1').reshape(H,W).astype(bool);acc=np.fromfile('../w119-ecology-work/K5/K-acc.bin','i4').reshape(H,W)
hubs=json.load(open('../w118-recovered/routes-source/hubs.json'));ids=np.array([x['cell_id'] for x in hubs]);assert len(ids)==len(set(ids))==397
M=np.load('/tmp/livs-w118-terrain/protected-anchor-manifest.npz');protected=np.unpackbits(M['polar_mask_packed'])[:H*W].reshape(H,W).astype(bool)
for n in ['L_cell_id','D_cell_id','peak_cell_id']:protected.ravel()[M[n]]=True
assert np.all(A.ravel()[ids]) and np.array_equal(K[A],D[A]);sha=lambda a:hashlib.sha256(a.tobytes()).hexdigest()
assert sha(K)=='238cb9e2882a2feaa06c53fcf885c29c79fdea224fc66924c4414d3dc3fd6cc0'
def xyz(r,c):
 a=(c+.5)*2*np.pi/W-np.pi;b=np.arcsin(1-2*(r+.5)/H);return np.stack([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)],axis=-1)
def dist(r,c,rr,cc):return 2*R*np.arcsin(np.minimum(1,np.linalg.norm(xyz(r,c)-xyz(rr,cc),axis=-1)/2))
hr,hc=np.divmod(ids,W);er,ec=np.where(sea&maximum_filter(L,size=3,mode=('nearest','wrap')));tree=cKDTree(xyz(er,ec));dcoast=2*R*np.arcsin(np.minimum(1,tree.query(xyz(hr,hc),workers=2)[0]/2))/1000
# Major catchment diagnostic, not verified river: preserve all such cells except a hub itself in H1 comparison.
channel=L&(acc>=1000)
hubmask=np.zeros_like(L);hubmask.ravel()[ids]=True
rows=[]
for idx,s in enumerate(hubs):
 i=s['cell_id'];r,c=divmod(i,W);z=int(K[r,c]);rr,cc0=np.mgrid[max(0,r-3):min(H,r+4),c-3:c+4];cc=cc0%W;m=L[rr,cc]&~hubmask[rr,cc];f=F[rr[m],cc[m]];k=K[rr[m],cc[m]]
 card=[]
 for dr,dc in [(0,1),(0,-1),(1,0),(-1,0)]:
  a,b=r+dr,(c+dc)%W
  if not(0<=a<H and L[a,b]):continue
  d=float(dist(r,c,a,b));card.append((abs(z-int(K[a,b]))/d*100,a,b,d))
 row=dict(hub_id=s['hub_id'],country_id=s['country_id'],cell_id=i,longitude=s['longitude'],latitude=s['latitude'],K5_height_m=z,coast_hint=s.get('coast_context'),water_hint=s.get('water_context'),actual_coast_km=float(dcoast[idx]),local_major_acc_cells=int(channel[rr,cc].sum()),hub_acc=int(acc[r,c]),ring_land_count=int(len(k)),protected_nonhub=bool(protected[r,c]),card_exit_pct=[float(x[0]) for x in card],screened=False)
 if len(k)>=8 and card:
  p=np.percentile(k,[10,50,90]);q=np.percentile(f,[10,50,90]);outside=max(p[0]-z,z-p[2]);outsidef=max(q[0]-z,z-q[2]);grades=np.array([x[0] for x in card])
  check=outside>=100 and outsidef>=100 and np.sign(z-p[1])==np.sign(z-q[1]) and abs(z-p[1])>=120 and abs(z-q[1])>=120 and (grades.min()>3 or (grades.max()>12 and np.median(grades)>6)) and not protected[r,c]
  row.update(K5_ring_p10_p50_p90=p.tolist(),F_ring_p10_p50_p90=q.tolist(),outside_K5_m=float(outside),outside_F_m=float(outsidef),screened=bool(check))
  if check:
   # Robust local linear fit using outer ring only; trim extreme residuals once, clamp predicted center to full ring p10/p90.
   outer=m&(np.maximum(abs(rr-r),abs(cc0-c))>=2)&~channel[rr,cc]
   if outer.sum()<8:outer=m
   X=np.stack([np.ones(outer.sum()),(rr-r)[outer],(cc0-c)[outer]],1);y=K[rr[outer],cc[outer]].astype(float)
   coef=np.linalg.lstsq(X,y,rcond=None)[0];res=y-X@coef;keep=abs(res-np.median(res))<=max(50,2.5*np.median(abs(res-np.median(res))))
   if keep.sum()>=6:coef=np.linalg.lstsq(X[keep],y[keep],rcond=None)[0]
   coef[0]=np.clip(coef[0],p[0],p[2]);row['terrain_plane_coeff']=coef.tolist()
   row['mixed_method']='H2' if z<=300 and (dcoast[idx]<=5 or row['local_major_acc_cells']>0) else 'H1'
   # Stable cardinal approach on actual land, avoid all other hubs, protected geology, major drainage.
   opt=[x for x in card if not(A[x[1],x[2]] or channel[x[1],x[2]])]
   row['approach_neighbor_cell']=int(min(opt)[1]*W+min(opt)[2]) if opt else None
 row['K5_min_exit_pct']=min(row['card_exit_pct']) if card else None
 rows.append(row)
assert sum(x['screened'] for x in rows)==100
for name in ['Hstrict']:
 A2=A.copy();num=np.zeros(K.shape,'f4');weight=np.zeros(K.shape,'f4')
 for row in rows:
  if not row['screened'] or row['K5_min_exit_pct']<=6:continue
  i=row['cell_id'];r,c=divmod(i,W);z=row['K5_height_m'];method=row['mixed_method'] if name=='Hstrict' else name
  if method=='H1':
   # Smooth plane fitting radius 3 native cells, no changes to other hub or protected/channel cells.
   A2[r,c]=False;rr,cc0=np.mgrid[max(0,r-3):min(H,r+4),c-3:c+4];cc=cc0%W
   d=np.hypot(rr-r,cc0-c);w=(.5+.5*np.cos(np.pi*np.minimum(d,3)/3));w*=L[rr,cc]&~A[rr,cc]&~channel[rr,cc]
   w[rr==r]=w[rr==r];w[(rr==r)&(cc==c)]=1
   a,b,e=row['terrain_plane_coeff'];target=np.clip(a+b*(rr-r)+e*(cc0-c),1,8500)
  else:
   n=row['approach_neighbor_cell']
   if n is None:continue
   nr,nc=divmod(n,W);dc=(nc-c+W//2)%W-W//2;d0=float(dist(r,c,nr,nc));old=int(K[nr,nc]);desired=np.clip(old,z-.06*d0,z+.06*d0);delta=np.clip(desired-old,-200,200)
   rr,cc0=np.mgrid[max(0,nr-2):min(H,nr+3),c+dc-2:c+dc+3];cc=cc0%W;d=np.hypot(rr-nr,cc0-(c+dc));w=(.5+.5*np.cos(np.pi*np.minimum(d,2)/2));w*=L[rr,cc]&~A[rr,cc]&~channel[rr,cc];target=K[rr,cc]+delta
  num[rr,cc]+=w*(target-K[rr,cc]);weight[rr,cc]+=w
 T=K.copy();T[L]=np.rint(K[L]+num[L]/np.maximum(1,weight[L])).clip(1,8500).astype('i2')
 lo=np.full(K.shape,1,'i2');hi=np.full(K.shape,8500,'i2');lo[A2]=D[A2];hi[A2]=D[A2];T[A2]=D[A2]
 # Preserve all non-hub major catchment cells exactly, feasible witness K5 (not D).
 river=channel&~hubmask;lo[river]=K[river];hi[river]=K[river];T[river]=K[river]
 # Preserve all terrain beyond actual candidate target support; allow 2-cell graph transition around it only.
 support=(T!=K);buffer=maximum_filter(support,size=5,mode=('nearest','wrap'));fixed=L&~buffer&~A2;lo[fixed]=K[fixed];hi[fixed]=K[fixed]
 out=pathlib.Path(name)
 for n,a in [('D',D),('target',T),('land',L.astype('u1')),('anchor',A2.astype('u1')),('lower',lo),('upper',hi)]:a.tofile(out/f'{n}.bin')
 for n in ['road_a','road_b','road_cap']:(out/f'{n}.bin').write_bytes(b'')
 print(name,'release',int((A&~A2).sum()),'target changes',int(support.sum()),'buffer',int(buffer.sum()),'major accum fixed',int(river.sum()))
pathlib.Path('hub-screen-ledger-strict.json').write_text(json.dumps(rows,indent=2))
print('selected',sum(x['screened'] for x in rows),'mixed H1/H2',sum(x.get('mixed_method')=='H1' for x in rows),sum(x.get('mixed_method')=='H2' for x in rows))
