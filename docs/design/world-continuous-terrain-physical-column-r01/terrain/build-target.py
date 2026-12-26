#!/usr/bin/env python3
"""Global continuous terrain candidate pre-processing, no climate or regional role inputs."""
import sys,pathlib,json,hashlib,os, numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from scipy.interpolate import RegularGridInterpolator
from PIL import Image,ImageDraw
from read_relief import readgrid
BASE=pathlib.Path(__file__).resolve().parent;P=pathlib.Path(os.environ.get("F_OUTPUT",str(BASE)));P.mkdir(parents=True,exist_ok=True);W,H=3000,1500;R=1250.;N=W*H
WORK=pathlib.Path(sys.argv[1]);S=pathlib.Path(sys.argv[2]);relief=pathlib.Path(sys.argv[3]);dfile=pathlib.Path(sys.argv[4]);geo=pathlib.Path(sys.argv[5]);hfile=pathlib.Path(sys.argv[6]);dpatch=pathlib.Path(sys.argv[7]);r03=pathlib.Path(sys.argv[8]);r04=pathlib.Path(sys.argv[9])
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def hsh(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
assert sha(relief)=='d14721201a98cc407363d85e0488be30840844277a055701ac7b8a0757e7c17d'
z,meta,attrs=readgrid(relief);interp=RegularGridInterpolator((z['lat'],z['lon']),z['z'],bounds_error=False,fill_value=None)
D=np.fromfile(dfile,np.int16).reshape(H,W);assert hsh(D)=='c190ef4dce6cdb4a780e3579ec3ee37e60656226a87c62f5df72ffd5205463ff'
top=np.load(S/'combined-land-topology.npz');land=top['landmask'];sea=top['largest_ocean_4near'];assert land.sum()==1664541
owner=np.load(S/'territorial-allocation-W108.npz')['territorial_index_candidate']
# reproduce R04 C6 translation from frozen R03 labels; no political boundary.
r03arr=np.zeros((H,W),bool)
for i,runs in enumerate(json.load(open(r03))['rows']):
 for a,b in runs:r03arr[i,a:b]=True
r04m=json.load(open(r04));move=r04m['C6_move'];lab,n=ndimage.label(r03arr,structure=np.ones((3,3),int));c6_orig=np.isin(lab,move['source_component_labels']);assert c6_orig.sum()==move['land_pixels_preserved']
moved=np.roll(ndimage.shift(c6_orig.astype(np.uint8),(move['dy_pixels'],0),order=0,mode='constant',cval=0),move['dx_pixels'],axis=1).astype(bool)
assert moved.sum()==c6_orig.sum()
c6=(moved|ndimage.binary_dilation(moved,iterations=10))&land
# Original same source raster as W114 correspondence.
def xy(lo,la):return (lo+180)/360*W,(1-np.sin(np.radians(la)))*H/2
im=Image.new('L',(W,H),0);dr=ImageDraw.Draw(im)
for f in json.load(open(geo))['features']:
 for j,q in enumerate(f['geometry']['coordinates']):dr.polygon([xy(*v) for v in q],fill=1 if j==0 else 0)
earth=np.asarray(im,dtype=bool).copy();assert hsh(earth)=='1232ac08bae2e2ae79ef0806576f49f6516068850b96f902562101d751d77792'
ids=np.flatnonzero(land.ravel());r,c=np.divmod(ids,W);au=c6.ravel()[ids]
x=(c+.5)/W*2-1;y=1-2*(r+.5)/H
x+=np.where(au,-2*move['dx_pixels']/W,0);y+=np.where(au,2*move['dy_pixels']/H,0);x=(x+1)%2-1
sx=(x+.035*np.sin(np.pi*y*1.4)+.035*np.cos(np.pi*x-y*2)*(1-y*y)+.009*np.sin(3*np.pi*x+y*2)*(1-y*y)+1)%2-1
sy=y+(1-y*y)*(.038*np.sin(np.pi*x+y*1.5)-.025*np.cos(2*np.pi*x-y*2)+.008*np.sin(3*np.pi*x+y*2))
sxlo=sx*180;syla=np.degrees(np.arcsin(np.clip(sy,-1,1)))
# Pixel centre interpolation with periodic wrap: near dateline extrapolation replaced by nearest periodic representation.
lo=z['lon'];la=z['lat'];zz=z['z']
# Original axes ascending, extend longitude by wrap copies, lat clamp at half-cell endpoints.
assert np.all(np.diff(lo)>0) and np.all(np.diff(la)>0)
interp=RegularGridInterpolator((la,np.r_[lo[-1]-360,lo,lo[0]+360]),np.concatenate([zz[:,-1:],zz,zz[:,:1]],axis=1),bounds_error=True)
src=interp(np.column_stack([np.clip(syla,la[0],la[-1]),sxlo]))
er=np.clip(np.rint((1-sy)*H/2).astype(int),0,H-1);ec=np.rint((sx+1)*W/2).astype(int)%W
srcmask=earth[er,ec]
valid=(srcmask|(src>=300)) # strong positive independent relief can recover small islands omitted by 1:110m mask
source=np.zeros((H,W),np.float32);source.ravel()[ids]=np.maximum(1,src).astype(np.float32)
sv=np.zeros((H,W),np.float32);sv.ravel()[ids]=valid.astype(np.float32)
# Normalized convolution keeps water outside both numerator and support; no artificial offshore depression.
def gf(a,s):return ndimage.gaussian_filter(a,sigma=s,mode=('nearest','wrap'))
def field(s):
 denom=gf(sv,s);num=gf(source*sv,s)
 return np.divide(num,denom,out=D.astype(np.float32).copy(),where=denom>1e-6)
fine=field(1);broad=field(8);Z=.8*fine+.2*broad
conf=gf(sv,4)/np.maximum(gf(land.astype(np.float32),4),1e-6);conf=np.clip(conf,0,1)
# Exact world-ocean edge spherical distance capped for this local coastline transition.
def xyz(lo,la):
 a,b=np.radians(lo),np.radians(la);return np.stack([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)],axis=-1)
def loc(r,c):return (c+.5)*360/W-180,np.degrees(np.arcsin(1-2*(r+.5)/H))
edge=sea&ndimage.maximum_filter(land,size=3,mode=('nearest','wrap'));ey,ex=np.where(edge);tree=cKDTree(xyz(*loc(ey,ex)));q=xyz(*loc(r,c))
ch=tree.query(q,distance_upper_bound=2*np.sin(30/(2*R)),workers=3)[0]
coast=np.where(np.isfinite(ch),2*R*np.arcsin(np.minimum(1,ch/2)),1e6)
Zv=Z.ravel()[ids];d0=D.ravel()[ids].astype(float)
# Height cap only close to actual world coast: real steep old coast can remain; no flattening old mountains.
cap=np.maximum(d0,60+250*coast)
Zv=np.minimum(Zv,cap)
w=.8*conf.ravel()[ids]
target=D.copy();target.ravel()[ids]=np.rint(d0+w*(Zv-d0)).clip(1,8500).astype(np.int16)
# Preserve explicit known prior local corrections and all hubs, polar domains and highest candidate elevation.
hubs=json.load(open(hfile));hi=np.array([r['cell_id'] for r in hubs]);assert len(hi)==397
lp=np.load(S/'L-from-C-height-patch.npz')['cell_id'];dp=np.load(dpatch)['cell_id']
A=np.zeros((H,W),bool);A.ravel()[hi]=True;A.ravel()[lp]=True;A.ravel()[dp]=True;A|=(D==D.max())&land
latitude=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H))
lab2,n=ndimage.label(land,structure=np.ones((3,3),int));lo7,la7=r04m['labels_lon_lat']['C7'];r7=int((1-np.sin(np.radians(la7)))*H/2);c7=int((lo7+180)/360*W)%W;label7=lab2[r7,c7];assert label7>0
polar=land&((lab2==label7)|(latitude[:,None]<=-60)|(latitude[:,None]>=70)|((latitude[:,None]>=60)&(D>=1000)))
A|=polar;A&=land
# Soft near-anchor transition, but exact constraint handled by graph envelopes afterward.
target[A]=D[A];assert np.all(target[land]>0)
for name,a in [('D.bin',D),('target.bin',target),('land.bin',land.astype(np.uint8)),('anchor.bin',A.astype(np.uint8))]:a.tofile(WORK/name)
np.savez_compressed(P/'protected-anchor-manifest.npz',hub_cell_id=hi.astype(np.int32),L_cell_id=lp.astype(np.int32),D_cell_id=dp.astype(np.int32),peak_cell_id=np.flatnonzero((D==D.max())&land).astype(np.int32),polar_mask_packed=np.packbits(polar.ravel()),c6_moved_mask_packed=np.packbits(c6.ravel()))
summary={'status':'global target generated; not projected/accepted','source_original_sha256':sha(relief),'source_global_attrs':attrs,'source_metadata':meta,
 'inputs':{str(p.name):sha(p) for p in [dfile,geo,hfile,dpatch,r03,r04,S/'L-from-C-height-patch.npz',S/'combined-land-topology.npz',S/'territorial-allocation-W108.npz']},'D_native_sha256':hsh(D),'target_native_sha256':hsh(target),'land_sha256':hsh(land),'sea_sha256':hsh(sea),'owner_sha256':hsh(owner),'C6_original_moved_cells':int(moved.sum()),'C6_current_shift_cells':int(c6.sum()),'source_land_on_world_land':int(srcmask.sum()),'strong_positive_reference_additional':int((valid&~srcmask).sum()),'source_confidence_positive':int((w>1e-6).sum()),'full_reference_valid_world_land':int(valid.sum()),'world_coastal_land_within30km':int(np.isfinite(ch).sum()),'protected_cells_total':int(A.sum()),'polar_protected':int(polar.sum()),'peak_protected':int(((D==D.max())&land).sum()),'target_delta_cells':int((target!=D).sum()),'source_relief_minmax_m':[float(src.min()),float(src.max())]}
(P/'target-provenance.json').write_text(json.dumps(summary,indent=2));print(summary)
