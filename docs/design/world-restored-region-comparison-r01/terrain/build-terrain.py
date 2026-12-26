#!/usr/bin/env python3
"""WORLD107 relief comparison, design candidate only. Run with verified inputs from
fixed commit d5083a59b7c8cc122fec9aa89a24b0095597b6e6.
All W51/W71 old land and inland waters retained. No generated runoff/soil or navigation claim."""
import os,sys,hashlib,json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
src=Path(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
sha=lambda a:hashlib.sha256(a.tobytes()).hexdigest()
filehash=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
w=np.load(src/'elevation-candidate.npz');oldL=w['landmask'].copy();oldO=w['oceanmask'].copy();z=w['height_m'].copy()
p=np.load(src/'island-patch.npz');r0,r1,c0,c1=p['crop'];oldL[r0:r1,c0:c1]=p['landmask'];oldO[r0:r1,c0:c1]=p['oceanmask']
print(p.files)
for k in ('height_m','height','elevation_m'):
 if k in p: z[r0:r1,c0:c1]=p[k]; break
else: raise ValueError('W71 height field not found')
t=np.load(src/'combined-land-topology.npz');L=t['landmask'];O=t['largest_ocean_4near'];A=L&~oldL;iso=oldO&~O&~L;assert A.sum()==31755 and iso.sum()==2 and not (oldL&~L).any()
assert sha(oldL)=='0a14fa40da75828416592a1c593a9859f3bb003083916b87c0585e002f6efcb6'
assert sha(oldO)=='ca7e3535f312b0866187a4da7016559075558b4258c7c645fa89b68ce1dc8eb6'
hubs=json.loads((src/'hubs.json').read_text());print('hubs',type(hubs),str(hubs)[:250])
if isinstance(hubs,dict):hubs=hubs['hubs']
hubcells=np.array([h['cell_id'] for h in hubs]);assert len(hubcells)==397 and oldL.ravel()[hubcells].all()
H,W=L.shape; R=1250.
yy,xx=np.where(A)
def lonlat(y,x):
 return np.radians((x+.5)*360/W-180),np.arcsin(1-2*(y+.5)/H)
def xyz(y,x):
 lo,la=lonlat(y,x);return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
def arc(d):return 2*R*np.arcsin(np.clip(d/2,0,1))
def dmask(m):
 # local repair patches never touch wrap or poles; distances only used in bounded low-latitude neighbourhoods
 return ndi.distance_transform_edt(m)
dcoast=dmask(L); dold=dmask(~oldL); doldcoast=dmask(oldL); dstnew=dmask(~A)
# Geographic KD with coarse representative points sampled on every fourth cell;
# force interior samples if available, edge sample set separate.
sample=oldL.copy();sample &= np.indices(L.shape)[0]%4==0;sample &= np.indices(L.shape)[1]%4==0
sy,sx=np.where(sample)
def extrapolate(sy,sx,ty,tx,k=24,scale=15.):
 d,i=cKDTree(xyz(sy,sx)).query(xyz(ty,tx),k=k,workers=2);d=arc(d)
 wt=np.power(np.maximum(d,1.)+scale,-2)
 return np.sum(wt*z[sy[i],sx[i]],axis=1)/np.sum(wt,axis=1)
prox=extrapolate(sy,sx,yy,xx,16,5.)
# Baseline A: old coastal-neighbour altitude interpolation; only replacement cells.
za=z.copy();za[A]=np.maximum(1,np.rint(np.minimum(prox,40+prox*(1-np.exp(-(dcoast[A]-1)/6))))).astype('i2');za[iso]=-32768
# Hybrid B: inferred regional interior support using W51 land >= 8 cells inland.
iy,ix=np.where(sample&(doldcoast>=8));regional=extrapolate(iy,ix,yy,xx,32,28.)
# coast signed datum (old W51 coastal edges at <=40m), smooth inland growth;
# low-amplitude, deterministic waviness gives coarse undulation only, no invented geological survey.
lo,la=lonlat(yy,xx); wave=(np.sin(lo*19+la*13)*np.cos(la*17-lo*11)+.45*np.sin(lo*47-la*29))/1.45
d=dcoast[A]; f=1-np.exp(-(d-1)/10)
reg=np.maximum(70,regional)*(.92+.08*wave)
shape=30+f*(reg-30)
# Existing inland height support near old/new seam is exact nearest actual old-land sample.
_, inds=ndi.distance_transform_edt(~oldL,return_indices=True)
nearest=z[inds[0,yy,xx],inds[1,yy,xx]].astype(float)
mix=1-np.exp(-np.maximum(dold[A]-1,0)/5)
target=np.maximum(1, np.rint((1-mix)*nearest+mix*shape))
# at new coast reduce elevations to old design edge convention.
target=np.where(d<=1.01,np.minimum(target,40),target)
zb=z.copy();zb[A]=target.astype('i2');zb[iso]=-32768
# Near restored shores, update ocean only. The W51 shelf curve is a design prior.
# 15 cell zone≈30km x-scale at equator, exact km computed per-edge for diagnostics.
oband=O&(dstnew<=15)
do=dmask(O);delta=dstnew[oband];docean=do[oband]
prior=55+570*(1-np.exp(-np.maximum(docean-1,0)*2/20))+4400*(1-np.exp(-(np.maximum(docean-1,0)*2/105)**2))
depth=-z[oband].astype(float)
fade=(1-np.clip((delta-1)/14,0,1))**2
mixed=np.maximum(1,np.rint(depth*(1-fade)+prior*fade))
zb[oband]=-mixed.astype('i2')
# Candidate C: B plus broad mountain belts in the original Earth-reference coordinate
# frame before R03 warp. Geology shape inspirations are documented in README; not actual elevation data.
# Distances are LIVS arc distances, positions and amplitude are provisional design guides.
xn=xx/W*2-1; yn=1-2*yy/H
xsrc=(xn+.035*np.sin(np.pi*yn*1.4)+.035*np.cos(np.pi*xn-yn*2)*(1-yn**2)+.009*np.sin(3*np.pi*xn+yn*2)*(1-yn**2)+1)%2-1
ysrc=yn+(1-yn**2)*(.038*np.sin(np.pi*xn+yn*1.5)-.025*np.cos(2*np.pi*xn-yn*2)+.008*np.sin(3*np.pi*xn+yn*2))
sx=np.rint((xsrc+1)*W/2).astype(int)%W
sy=np.clip(np.rint((1-ysrc)*H/2).astype(int),0,H-1)
srcpos=xyz(sy,sx)
def line_belt(points,width,amp):
 pts=np.asarray(points)
 samples=np.concatenate([np.linspace(a,b,100) for a,b in zip(pts[:-1],pts[1:])])
 slon,slat=np.radians(samples[:,0]),np.radians(samples[:,1])
 sa=np.stack([np.cos(slat)*np.cos(slon),np.cos(slat)*np.sin(slon),np.sin(slat)],axis=-1)
 dist=arc(cKDTree(sa).query(srcpos,workers=2)[0])
 return amp*np.exp(-.5*(dist/width)**2)
structure=line_belt([(56.1,25.9),(56.4,24.1),(57.3,23.4),(58.6,23.3),(59.3,22.6)],8,2200)
structure+=line_belt([(46.4,34.6),(48.5,32.4),(51.7,30.1),(54.9,28.5),(56.4,27.5)],12,2700)
# constrain added relief to new candidate land with smoothly attenuated old and new shore seams;
# small hills where shore/old-land proximity only allows them, no forced regional summit.
coastfade=1-np.exp(-np.maximum(dcoast[A]-1,0)/4)
seamfade=1-np.exp(-np.maximum(dold[A]-1,0)/5)
zc=zb.copy()
zc[A]=np.maximum(1,np.rint(zb[A].astype(float)+structure*coastfade*seamfade)).astype('i2')
assert np.all(zc[L]>0) and np.all(zc[O]<0) and np.array_equal(zc[oldL],z[oldL])
assert np.all(za[L]>0) and np.all(zb[L]>0) and np.all(za[O]<0) and np.all(zb[O]<0) and not np.any(za[O]==-32768) and not np.any(zb[O]==-32768)
assert np.array_equal(z[oldL],zb[oldL]) and np.array_equal(z[oldL],za[oldL])
for v,name in [(za,'A'),(zb,'B'),(zc,'C')]:
 assert np.array_equal(v.ravel()[hubcells],z.ravel()[hubcells]);assert np.array_equal(v[~(A|iso|oband)],z[~(A|iso|oband)])
 ch=v!=z;ry,rx=np.where(ch);np.savez_compressed(out/f'terrain-{name}-patch.npz',rows=ry.astype('i2'),cols=rx.astype('i2'),height_m=v[ch],new_land=A[ch],new_ocean=O[ch])
 print(name,len(ry))
 def verify(p):
  a=np.load(p);v2=z.copy();v2[a['rows'],a['cols']]=a['height_m'];assert np.array_equal(v2,v)
 verify(out/f'terrain-{name}-patch.npz')
def q(a):
 return dict(n=int(len(a)),min=float(a.min()),p50=float(np.median(a)),p95=float(np.percentile(a,95)),max=float(a.max())) if len(a) else {'n':0}
def edge_metrics(v,region=None):
 m=A if region is None else (A&region);pairs={'land_to_old_land':[],'new_shore_to_ocean':[],'new_land_internal':[],'modified_ocean_to_unchanged_ocean':[]}
 for di,dj in [(0,1),(1,0),(0,-1),(-1,0)]:
  r,c=np.where(m);rr=r+di;cc=(c+dj)%W
  for key,keep in [
    ('land_to_old_land',oldL[rr,cc]),('new_shore_to_ocean',O[rr,cc]),('new_land_internal',A[rr,cc])]:
   g=np.abs(v[r[keep],c[keep]].astype(float)-v[rr[keep],cc[keep]])
   dist=arc(np.linalg.norm(xyz(r[keep],c[keep])-xyz(rr[keep],cc[keep]),axis=1))
   pairs[key].append(g/np.maximum(.0001,dist)/10)
  # interface of shelf correction with untouched ocean
  band=oband if region is None else oband&region
  r,c=np.where(band);rr=r+di;cc=(c+dj)%W;keep=O[rr,cc]&~oband[rr,cc]
  g=np.abs(v[r[keep],c[keep]].astype(float)-v[rr[keep],cc[keep]])
  dist=arc(np.linalg.norm(xyz(r[keep],c[keep])-xyz(rr[keep],cc[keep]),axis=1))
  pairs['modified_ocean_to_unchanged_ocean'].append(g/np.maximum(.0001,dist)/10)
 return {k:q(np.concatenate(x)) for k,x in pairs.items()}
# Distinct W106 geographic regions via crop coordinates, not country assignment.
region_id=np.zeros(L.shape,np.uint8)
for i,name in [(1,'central'),(3,'arabia')]:
 p=np.load(src/(name+'.npz'));region_id[p['rows'],p['cols']]=i
p=np.load(src/'east-C2-hybrid.npz');a,b=np.where(p['added_land']);region_id[p['rows'][a],p['cols'][b]]=2
assert np.array_equal(region_id>0,A)
assert [(region_id==i).sum() for i in (1,2,3)]==[942,943,29870]
_, near=ndi.distance_transform_edt(~A,return_indices=True)
region_id=region_id[near[0],near[1]]
regions={n:region_id==i for i,n in [(1,'Central'),(2,'East'),(3,'Arabia')]}
diag={'status':'geometric design candidate only','inputs':{p.name:filehash(p) for p in [src/n for n in ['elevation-candidate.npz','island-patch.npz','combined-land-topology.npz','central.npz','east-C2-hybrid.npz','arabia.npz','hubs.json']]},'W106_new_land':int(A.sum()),'W106_isolated_old_ocean_now_inland_unresolved':np.flatnonzero(iso).tolist(),'old_land_preserved':int(oldL.sum()),'hubs_preserved':len(hubcells),'modified_ocean_band_cells':int(oband.sum()),'results':{}}
for name,v in [('A',za),('B',zb),('C',zc)]:
 diag['results'][name]={'candidate_height_sha256':sha(v),'added_land_height_m':q(v[A]),'changed_cells':int((v!=z).sum()),'new_shore_depth_m':q(-v[O&(dstnew<=1.01)]),'gradient_percent':edge_metrics(v),'regional':{}}
 for rn,region in regions.items():
  m=A&region
  diag['results'][name]['regional'][rn]={'new_land':int(m.sum()),'height_m':q(v[m]),'gradient_percent':edge_metrics(v,region)}
(out/'review.json').write_text(json.dumps(diag,ensure_ascii=False,indent=2)+'\n')
# Detailed plots rendered by separate draw script using sparse patches, no GUI.
print(json.dumps(diag['results'],ensure_ascii=False)[:6500])
