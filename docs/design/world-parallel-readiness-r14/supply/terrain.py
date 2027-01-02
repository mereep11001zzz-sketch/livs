from pathlib import Path
import numpy as np,csv,json,hashlib,os
D=Path(__file__).resolve().parent;R=D.parents[1];P=R/'parallel-r13/supply';Q=R/'parallel-r12/supply'
D=Path(os.environ.get('R14_OUTPUT',D));D.mkdir(parents=True,exist_ok=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def J(p):return json.loads(p.read_text())
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
# center & corner values unchanged. Inner square has 1/2 linear radial coordinate.
# Both variants are legitimate candidate surfaces; not stochastic confidence bounds.
xy=np.array([[.5,.5],[0,0],[1,0],[1,1],[0,1],[.25,.25],[.75,.25],[.75,.75],[.25,.75]])
tri=np.array([[0,5+i,5+(i+1)%4] for i in range(4)]+[[5+i,1+i,1+(i+1)%4] for i in range(4)]+[[5+i,1+(i+1)%4,5+(i+1)%4] for i in range(4)])
weights=np.abs(np.cross(xy[tri[:,1]]-xy[tri[:,0]],xy[tri[:,2]]-xy[tri[:,0]]))/2
assert weights.sum()==1
TR0=np.array([[0,1+i,1+(i+1)%4] for i in range(4)]);W0=np.full(4,.25)
def vertices(p,mode):
 f={'linear':.5,'center_hold':.25,'edge_hold':.75}[mode];return np.column_stack([p,p[:,0,None]+f*(p[:,1:]-p[:,0,None])])
def geom(p,mode):
 if mode=='legacy':return np.sort(p[:,TR0],axis=2),W0
 return np.sort(vertices(p,mode)[:,tri],axis=2),weights
def va(h,ts,w,A):
 # h vector, ts already sorted; normalized triangle volume & wet area.
 h=np.asarray(h)[:,None];a,b,c=ts.transpose(2,0,1);d=h-a
 above=(h>=c)&(h>a);lower=(d>0)&(h<=b)&~above;upper=(h>b)&~above
 den=np.where(lower,(b-a)*(c-a),1)
 V=np.where(above,h-(a+b+c)/3,np.where(lower,d**3/(3*den),0.))
 wet=np.where(above,1.,np.where(lower,d*d/den,0.))
 den=np.where(upper,(c-a)*(c-b),1.)
 V+=np.where(upper,(b-a)**2/(3*np.where(upper,c-a,1.))+h-b-((c-b)**3-(c-h)**3)/(3*den),0.)
 wet+=np.where(upper,1-(c-h)**2/den,0.)
 return (V*w).sum(axis=1)*A,(wet*w).sum(axis=1)*A
def invert(v,ts,w,A):
 l=ts.min(axis=(1,2));u=ts.max(axis=(1,2));mean=(ts.mean(axis=2)*w).sum(axis=1)
 top=va(u,ts,w,A)[0];a=(v>0)&(v<=top);out=np.where(v==0,l,v/A+mean)
 if a.any():
  j=np.flatnonzero(a);ll=l[j];uu=u[j];t=ts[j];vol=v[j];ar=A[j]
  for _ in range(42):
   h=(ll+uu)/2;q=va(h,t,w,ar)[0];ll=np.where(q<vol,h,ll);uu=np.where(q<vol,uu,h)
  out[j]=(ll+uu)/2
 return out
def sampled_curve(p,A,mode,ns=8):
 # per-cell stage matrix in chunks, vectorized; duplicate elevations removed.
 t,w=geom(p,mode);vv=vertices(p,mode);out=[]
 for start in range(0,len(p),256):
  a=A[start:start+256];v=vv[start:start+256];tt=t[start:start+256];L=np.sort(v,axis=1);h=(L[:,:-1,None]+np.diff(L,axis=1)[:,:,None]*np.arange(ns)[None,None,:]/ns).reshape(len(v),-1);h=np.column_stack([h,L[:,-1]])
  n,m=h.shape;V=va(h.ravel(),np.repeat(tt,m,axis=0),w,np.repeat(a,m))[0].reshape(n,m)
  for hh,vol in zip(h,V):
   k=np.r_[True,np.diff(hh)>0];hh=hh[k];vol=vol[k];vol[0]=0;assert np.all(np.diff(vol)>0)
   out.append((hh,vol))
 return out
def source_lock():
 lock=[]
 for parent,names in [(P,['TRACK-SUMMARY.json','SOURCE-TO-SUPPLY.json','SOURCE-DENIAL-CONTROLS.json','DEEPEST-CELLS.tsv','N03-CAPACITY-SENSITIVITY.json','CLOSED-COMPONENT-CHECKS.tsv','R12-R13-COMPARISON.json','route-monthly.tsv','cached_route.cpp']),(Q,['subcell-geometry.tsv','face-crests.tsv'])]:
  md={x['path']:x['sha256'] for x in J(parent/'TRACK-MANIFEST.json')['files']}
  if parent==P:names+=sorted(x.name for x in P.glob('*-curve16-ns8-init0-cells.tsv'))+sorted(x.name for x in P.glob('*-D?-mid-curve16.tsv'))+sorted(x.name for x in P.glob('*-D4-mid-curve16-ns4-init0-monthly.tsv'))+sorted(x.name for x in P.glob('*-D?-mid-curve16-ns8-init0-monthly.tsv'))
  for n in names:
   p=parent/n;assert H(p)==md[n],n;lock.append(dict(path=str(p.relative_to(R)),sha256=H(p),bytes=p.stat().st_size))
 p=P/'TRACK-MANIFEST.json';lock.append(dict(path=str(p.relative_to(R)),sha256=H(p),bytes=p.stat().st_size));dump('source-lock.json',lock)
def group_inputs():
 cells=T(Q/'subcell-geometry.tsv');groups=list(dict.fromkeys(x['group'] for x in cells))
 for g in groups:
  nd=[x for x in cells if x['group']==g];nd.sort(key=lambda x:int(x['index']))
  p=np.array([[float(x[k]) for k in ('center_z_m','NW_m','NE_m','SE_m','SW_m')] for x in nd]);A=np.array([float(x['area_m2']) for x in nd]);ids=np.array([int(x['cell_id']) for x in nd]);yield g,p,A,ids
if __name__=='__main__':
 source_lock();rows=[];audit=[]
 for g,p,A,ids in group_inputs():
  print(g,flush=True)
  # Edge corners used by both adjoining cells; duplicated corners must agree.
  d={};mismatch=0;checks=0
  for i,cid in enumerate(ids):
   y,x=divmod(int(cid),3000)
   for (dy,dx),z in zip([(0,0),(0,1),(1,1),(1,0)],p[i,1:]):
    key=(y+dy,(x+dx)%3000)
    if key in d:checks+=1;mismatch+=int(d[key]!=z)
    d[key]=z
  assert mismatch==0
  for mode in ('center_hold','edge_hold'):
   v=vertices(p,mode);assert (v[:,:5]==p).all();assert (v.min(axis=1)==p.min(axis=1)).all()
   curves=sampled_curve(p,A,mode)
   audit.append(dict(group=g,mode=mode,cells=len(p),shared_corner_checks=checks,mismatch=mismatch,center_checks=len(p),minmax_preserved=True,max_curve_points=max(len(h) for h,V in curves),actual_qualified=False))
   # Dynamic only N03 variants; smaller groups are also independently replayed.
   if g=='N03-LOCAL-UNION' or g=='N06-SOUTH-30':
    for conn in (4,8):
     raw=(P/f'{g}-D{conn}-mid-curve16.tsv').read_text().splitlines();n=len(p)
     dst=D/f'{g}-D{conn}-{mode}.tsv'
     with dst.open('w') as f:
      f.write(raw[0]+'\n')
      for orig,(h,V) in zip(raw[1:n+1],curves):
       t=orig.split();v=[*t[:5],str(len(h)),*[format(x,'.17g') for pt in zip(h,V) for x in pt],*t[-12:]];f.write(' '.join(v)+'\n')
      f.write('\n'.join(raw[n+1:])+'\n')
   t,w=geom(p,mode);t0,w0=geom(p,'legacy')
   for conn in (4,8):
    file=P/f'{g}-D{conn}-mid-curve16-ns8-init0-cells.tsv'
    data=np.loadtxt(file,skiprows=1,usecols=(1,2,3,4))
    for mo in range(1,13):
     mm=data[data[:,0]==mo];assert np.array_equal(mm[:,1],np.arange(len(p)))
     vol=mm[:,2];j=np.flatnonzero(vol>0)
     if not len(j):
      rows.append(dict(group=g,mode=mode,connectivity=f'D{conn}',month=mo,wet_cells=0,volume_total_m3=0,capacity_difference_L1_relative=0,max_geometry_stage_delta_m=0,max_numeric_legacy_delta_m=0,max_depth_m=0,deep_cell_id=-1,deep_raw_center_m=0,deep_inferred_min_m=0,deep_stage_m=0,wet_area_m2=0,inversion_max_scaled_residual=0,actual_qualified=False));continue
     stage=invert(vol[j],t[j],w,A[j]);old=invert(vol[j],t0[j],w0,A[j]);rec,wet=va(stage,t[j],w,A[j]);base,_=va(old,t0[j],w0,A[j]);ref,_=va(old,t[j],w,A[j])
     ix=int(np.argmax(stage-p[j].min(axis=1)))
     rows.append(dict(group=g,mode=mode,connectivity=f'D{conn}',month=mo,wet_cells=len(j),volume_total_m3=float(vol.sum()),capacity_difference_L1_relative=float(abs(ref-base).sum()/vol.sum()),max_geometry_stage_delta_m=float(abs(stage-old).max()),max_numeric_legacy_delta_m=float(abs(mm[j,3]-old).max()),max_depth_m=float((stage-p[j].min(axis=1)).max()),deep_cell_id=int(ids[j[ix]]),deep_raw_center_m=float(p[j[ix],0]),deep_inferred_min_m=float(p[j[ix]].min()),deep_stage_m=float(stage[ix]),wet_area_m2=float(wet.sum()),inversion_max_scaled_residual=float((abs(rec-vol[j])/np.maximum(1,vol[j])).max()),actual_qualified=False))
  write('FIXED-VOLUME-SENSITIVITY.tsv',rows);dump('GEOMETRY-AUDIT.json',audit)
