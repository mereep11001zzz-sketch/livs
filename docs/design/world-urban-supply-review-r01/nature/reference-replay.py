#!/usr/bin/env python3
"""Rasterize public domain country outline reference; exactly reproduce R03 transform + C6 R04 relocation.
Source labels are cartographic features, not real or LIVS legal status."""
from pathlib import Path
import json,numpy as np,hashlib,os
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
P=Path(os.getenv('LIVS_W105_OUT',str(Path(__file__).resolve().parent)));D=P.parent;W,H=3000,1500
src=json.loads((Path(os.getenv('LIVS_PROJECT_DESIGN','/workspace/scratch/b46886e90ef6/livs-geo-cache/docs/design'))/'world-borders-r01/earth-country-geometry-reference.json').read_text())
f=src['features'];codes=['NONE']+[q['properties']['code'] for q in f]
assert len(f)==177 and len(set(codes))==178
source=np.zeros((H,W),np.uint16);overlap=0
def xy(lon,lat):return ((lon+180)/360*W,(1-np.sin(np.radians(lat)))*H/2)
for i,feature in enumerate(f,1):
 g=feature['geometry'];polys=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
 im=Image.new('1',(W,H),0);draw=ImageDraw.Draw(im)
 for p in polys:
  for j,ring in enumerate(p):
   draw.polygon([xy(*t) for t in ring],fill=1 if j==0 else 0)
 mask=np.asarray(im,dtype=bool);overlap+=int((mask&(source>0)).sum());source[mask]=i
orig=np.zeros((H,W),bool)
for y,runs in enumerate(json.loads(((P/'r03-landmask-reference.json') if (P/'r03-landmask-reference.json').exists() else D/'world-map-draft-r03/landmask-rle.json').read_text())['rows']):
 for a,b in runs:orig[y,a:b]=True
yy,xx=np.mgrid[0:H,0:W];xn=xx/W*2-1;yn=1-yy/H*2
xsrc=(xn+.035*np.sin(np.pi*yn*1.4)+.035*np.cos(np.pi*xn-yn*2)*(1-yn**2)+.009*np.sin(3*np.pi*xn+yn*2)*(1-yn**2)+1)%2-1
ysrc=yn+(1-yn**2)*(.038*np.sin(np.pi*xn+yn*1.5)-.025*np.cos(2*np.pi*xn-yn*2)+.008*np.sin(3*np.pi*xn+yn*2))
sy=np.clip(np.rint((1-ysrc)*H/2).astype(int),0,H-1);sx=np.rint((xsrc+1)*W/2).astype(int)%W
ref03=source[sy,sx];ref03[~orig]=0
lab,n=ndi.label(orig,structure=np.ones((3,3),int));group=np.isin(lab,[94,97,100,102,103,104,105,106]);assert group.sum()==97360
rel=np.roll(ndi.shift(np.where(group,ref03,0),(32,0),order=0,mode='constant',cval=0),-475,axis=1)
ref04=np.where(group,0,ref03);assert not np.any((ref04>0)&(rel>0));ref04=np.maximum(ref04,rel)
R=np.load(Path(os.getenv('LIVS_W101_DESIGN','/tmp/livs-w101-nature/docs/design'))/'world-resources-r01/resources-candidate.npz');L=R['landmask'];assert L.sum()==1632806
ref04[~L]=0
# nearest cartographic core on existing R04 geography, only for fills on same existing connected land component.
# For islands with no cartographic core, keep 0 for separate decision; no nearest-state jump across seas.
co,cn=ndi.label(L,structure=np.ones((3,3),int));regions=np.zeros_like(ref04);regions[:]=ref04
areas=np.bincount(co.ravel());bbox=ndi.find_objects(co)
for id,sl in enumerate(bbox,1):
 local=co[sl]==id;rr=ref04[sl];srcmask=local&(rr>0)
 if not srcmask.any():continue
 holes=local&~srcmask
 if holes.any():
  indices=ndi.distance_transform_edt(~srcmask,return_distances=False,return_indices=True)
  dest=regions[sl];dest[holes]=rr[indices[0][holes],indices[1][holes]]
assert not np.any(regions[~L])
np.savez_compressed(P/'reference-raster.npz',source=source,source_warped_core=ref04,source_filled_same_land=regions)
print('overlap raster edge',overlap,'unfilled islands',int((L&(regions==0)).sum()),'reference cores used',len(np.unique(ref04[L&(ref04>0)])))
