import numpy as np, json,pathlib,heapq,hashlib
from scipy import ndimage as ndi
from PIL import Image,ImageDraw
D=pathlib.Path(__file__).parent;S=pathlib.Path('/tmp/livs-w106-source')
W,H=3000,1500
codes=json.load(open(D/'reference-summary.json'))['codes']
atlas_ids=json.load(open(D/'atlas-review.json'))['id_grid_index']
basefull=np.load(S/'effective-physical.npz')['landmask']; oceanfull=np.load(S/'effective-physical.npz')['oceanmask']
atlasfull=np.load(D/'effective-atlas.npz')['territorial_index']
rf=np.load(S/'reference-raster.npz')['source']
# Crop fixed extent around exact warped author cut
R0,R1,C0,C1=501,783,680,922
rs=np.arange(R0,R1);cs=np.arange(C0,C1);sl=np.s_[R0:R1,C0:C1]
base=basefull[sl].copy();atlas=atlasfull[sl]
rr,cc=np.mgrid[R0:R1,C0:C1];xn=cc/W*2-1;yn=1-rr/H*2
xsrc=(xn+.035*np.sin(np.pi*yn*1.4)+.035*np.cos(np.pi*xn-yn*2)*(1-yn**2)+.009*np.sin(3*np.pi*xn+yn*2)*(1-yn**2)+1)%2-1
ysrc=yn+(1-yn**2)*(.038*np.sin(np.pi*xn+yn*1.5)-.025*np.cos(2*np.pi*xn-yn*2)+.008*np.sin(3*np.pi*xn+yn*2))
sy=np.clip(np.rint((1-ysrc)*H/2).astype(int),0,H-1);sx=np.rint((xsrc+1)*W/2).astype(int)%W
raw=rf[sy,sx]
def xy(lon,lat):return ((lon+180)/360*W,(1-np.sin(np.radians(lat)))*H/2)
def poly(points):
 im=Image.new('L',(W,H),0);ImageDraw.Draw(im).polygon([xy(*q) for q in points],fill=1);return np.asarray(im,dtype=bool)
cut=poly([(-84.5,12.7),(-79.9,12.6),(-76.8,10.1),(-74.9,7.0),(-79.5,3.3),(-83.1,4.0),(-84.8,8.6)])[sy,sx]
im=Image.new('L',(W,H),0); dr=ImageDraw.Draw(im)
for f in json.load(open(D/'earth-land.geojson'))['features']:
 for i,p in enumerate(f['geometry']['coordinates']):dr.polygon([xy(*q) for q in p],fill=int(i==0))
earth=np.asarray(im,dtype=bool)[sy,sx]
c8=np.ones((3,3),int);c4=ndi.generate_binary_structure(2,1)
labs,n=ndi.label(basefull,structure=c8);labs_crop=labs[sl]
island_ids=np.unique(labs_crop[cut&base]);print('islands',island_ids)
islands=np.isin(labs_crop,island_ids)
moat=ndi.binary_dilation(islands,structure=c8,iterations=3)&~islands
restore=cut&earth&~base&~moat
# Candidate A: full geographic coastal restore within old cut except existing island moat and new seaway corridor; no removal of old land.
# Grid path constrained to author's cut, with current land excluded, and 3-cell radius where restoration blocked.
# Search endpoints actual water points on different sides of original isthmus.
ptn=(590-R0,800-C0);pts=(670-R0,780-C0)
def shortest(cost,allow,start,end):
 H0,W0=allow.shape
 q=[(0.,start[0],start[1])]; ds=np.full(allow.shape,np.inf); ds[start]=0; parent={}
 while q:
  d,i,j=heapq.heappop(q)
  if d!=ds[i,j]:continue
  if (i,j)==end:
   out=[end];v=end
   while v!=start:v=parent[v];out.append(v)
   return np.array(out[::-1])
  for ni,nj in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
   if 0<=ni<H0 and 0<=nj<W0 and allow[ni,nj]:
    nd=d+cost[ni,nj]
    if nd<ds[ni,nj]: ds[ni,nj]=nd;parent[(ni,nj)]=(i,j);heapq.heappush(q,(nd,ni,nj))
 return None
protect=ndi.binary_dilation(base,structure=c8,iterations=3)
# avoid current islands and existing coastline to retain 3-cell water buffer wherever channel touches restoration.
allow=cut&~protect
for p in (ptn,pts): assert allow[p],p
# prefer geographic central corridor near old cut midpoint, but weighted cell restoration loss.
dist_to_mid=np.abs(cc-(800-.16*(rr-620)))
cost=1+restore.astype(float)*5+dist_to_mid/30
path=shortest(cost,allow,ptn,pts);assert path is not None
pm=np.zeros_like(base);pm[tuple(path.T)]=True
channel=ndi.binary_dilation(pm,structure=c8,iterations=3)
A=base|(restore&~channel)
# C: hybrid, reduce original land restoration to clipped PAN/CRI plus a connectivity-preserving base subset, and then reanchor missing geography.
# Keep local restore only around PAN/CRI original source footprint (no general restoration of COL/NIC, unless one-cell buffer to avoid jagged cut)
primary=(raw==codes.index('PAN'))|(raw==codes.index('CRI'))
hybrid_zone=ndi.binary_dilation(primary,structure=c8,iterations=2)
C=base|(restore&~channel&hybrid_zone)
B=base.copy()
# Topology: actual C4 and C5 anchors from R04, crop extension; actual ocean (not freshwater): use original oceanmask + retain? additions only.
loc=json.load(open(S/'world-map-draft-04.json'))['labels_lon_lat']
def pos(lon,lat):
 x,y=xy(lon,lat);return int(y),int(x)%W
p4=pos(*loc['C4']);p5=pos(*loc['C5'])
def full_variant(v):
 a=basefull.copy();a[sl]=v;return a
def top(v):
 a=full_variant(v);label,_=ndi.label(a,structure=c8)
 old_isl=[]
 for i in island_ids:
  old=(labs_crop==i); ids=np.unique(label[sl][old]);size=int((label==ids[0]).sum()) if len(ids)==1 and ids[0]>0 else None
  old_isl.append({'old_id':int(i),'old_area':int(old.sum()),'new_component_size':size,'same_component_only':size==int(old.sum())})
 ocean=oceanfull.copy();ocean[sl]&=~v
 ocean_crop=ocean[sl]
 ocean_restricted=ocean_crop&cut
 # exact water path through cut connecting two opposite coast sides, four neighbor.
 cp=shortest(np.ones_like(base,float),ocean_restricted,ptn,pts)
 # corridor width on raster: max possible clearance by eroding ocean, endpoints can be in same eroded component.
 width=0
 for k in range(0,10):
  mm=ndi.binary_erosion(ocean_crop,structure=c8,iterations=k) if k else ocean_crop
  if not mm[ptn] or not mm[pts]:break
  zz,_=ndi.label(mm&cut,c4)
  if zz[ptn] and zz[ptn]==zz[pts]:width=k
  else:break
 hubs=json.load(open(S/'W105-hubs.json'))
 hchanges=[];hlocal=[]
 for h in hubs:
  y,x=divmod(h['cell_id'],W)
  if R0<=y<R1 and C0<=x<C1:
   hlocal.append(h['hub_id'])
   if basefull[y,x]!=a[y,x]:hchanges.append(h['hub_id'])
 return {'north_south_land_separate_8':bool(label[p4]!=label[p5] and label[p4]>0 and label[p5]>0),'C4_component':int(label[p4]),'C5_component':int(label[p5]),'island_preservation':old_isl,'ocean_path_4_within_exact_cut':cp is not None,'ocean_path_length_edges':None if cp is None else int(len(cp)-1),'max_chebyshev_erosion_radius_cells':int(width),'hubs_total':len(hubs),'hubs_in_crop':hlocal,'changed_hubs':hchanges}

results=[]
for mrad in (1,2,3):
 moatx=ndi.binary_dilation(islands,structure=c8,iterations=mrad)&~islands
 full_restore=cut&earth&~base&~moatx
 hybrid_restore=full_restore&hybrid_zone
 for rad in (0,1,2,3):
  for method in ('current','priority-aware','no-explicit-cut'):
   if method=='no-explicit-cut' and rad>0:continue
   if method=='current': px=path
   elif method=='priority-aware':
    # Route through unmodified water where possible, and heavily penalise primary reference cells near the desired corridor.
    kernel=np.ones((2*rad+1,2*rad+1),int)
    penalty=ndi.convolve((hybrid_restore&primary).astype(int),kernel,mode='constant')
    loss=ndi.convolve(hybrid_restore.astype(int),kernel,mode='constant')
    allowx=cut&~ndi.binary_dilation(base,structure=c8,iterations=max(rad,1))
    if not allowx[ptn] or not allowx[pts]: continue
    px=shortest(1+penalty*8+loss*.2+dist_to_mid*.002,allowx,ptn,pts)
    if px is None:continue
   else:px=None
   zone=np.zeros_like(base)
   if px is not None:zone[tuple(px.T)]=True
   chx=ndi.binary_dilation(zone,structure=c8,iterations=rad) if rad else zone
   V=base|(hybrid_restore&~chx)
   t=top(V)
   p=int((V&(raw==codes.index('PAN'))).sum())
   c=int((V&(raw==codes.index('CRI'))).sum())
   out={'moat_radius':mrad,'corridor_radius':rad,'method':method,'PAN_overlap':p,'CRI_overlap':c,'added':int((V&~base).sum()),'separated':t['north_south_land_separate_8'],'ocean_path_4':t['ocean_path_4_within_exact_cut'],'erosion_radius':t['max_chebyshev_erosion_radius_cells'],'islands_preserved':all(i['same_component_only'] for i in t['island_preservation']),'changed_hubs':len(t['changed_hubs'])}
   print(out,flush=True)
   results.append((out,V,chx,px))
good=[x for x in results if x[0]['separated'] and x[0]['ocean_path_4'] and x[0]['islands_preserved'] and x[0]['changed_hubs']==0]
good.sort(key=lambda x:(-(x[0]['erosion_radius']>=3),-(x[0]['PAN_overlap']>=519),-x[0]['moat_radius'],-x[0]['PAN_overlap'],-x[0]['CRI_overlap'],x[0]['added']))
print('ALL GOOD TOP',[(x[0]) for x in good[:8]],flush=True)
out,v,ch,px=good[0];np.savez_compressed(D/'candidate-sensitivity-best.npz',land=v,channel=ch,path=np.empty((0,2),int) if px is None else px);(D/'sensitivity.json').write_text(json.dumps({'preferred':out,'trials':[x[0] for x in results]},indent=2))
