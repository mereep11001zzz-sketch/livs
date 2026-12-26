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
C_initial=base|(restore&~channel&hybrid_zone)
rad=3
priority_restore=restore&hybrid_zone
kernel=np.ones((2*rad+1,2*rad+1),int)
penalty=ndi.convolve((priority_restore&primary).astype(int),kernel,mode='constant')
loss=ndi.convolve(priority_restore.astype(int),kernel,mode='constant')
priority_path=shortest(1+penalty*8+loss*.2+dist_to_mid*.002,allow,ptn,pts);assert priority_path is not None
zone=np.zeros_like(base);zone[tuple(priority_path.T)]=True
priority_channel=ndi.binary_dilation(zone,structure=c8,iterations=3)
A_initial=A
A=base|(restore&~priority_channel)
C=base|(priority_restore&~priority_channel)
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
for name,v in [('base',base),('A',A),('B',B),('A_initial',A_initial),('C_initial',C_initial),('C',C)]:
 print(name,'added',int((v&~base).sum()),'removed',int((base&~v).sum()),'overlap',[(q,int(((raw==codes.index(q))&v).sum())) for q in ['PAN','CRI','COL','NIC']],top(v))
np.savez_compressed(D/'work-variants.npz',rows=rs,cols=cs,base=base,A=A,B=B,C=C,A_initial=A_initial,C_initial=C_initial,priority_channel=priority_channel,cut=cut,raw=raw,channel=channel,moat=moat,planned_path=path)
# Actual B/C translated source shape tests. Candidate footprint is a shape/reference relocation only, not a territorial assignment.
hubs=json.load(open(S/'W105-hubs.json'));local_hubs=[h for h in hubs if R0<=h['cell_id']//W<R1 and C0<=h['cell_id']%W<C1]
hmap={(h['cell_id']//W-R0,h['cell_id']%W-C0):h for h in local_hubs}
def shifts(v,code,limit=60,require_hub=False):
 shape=np.argwhere(raw==codes.index(code)); ownid={'PAN':'P023','CRI':'P024'}[code]
 own=atlas_ids.index(ownid)
 results=[]
 ownhub=[(y,x) for (y,x),h in hmap.items() if h['country_id']==ownid][0]
 other_hub=set((y,x) for (y,x),h in hmap.items() if h['country_id']!=ownid)
 other_hub_mask=np.zeros_like(v);
 for yy,xx in other_hub:other_hub_mask[yy,xx]=True
 for dy in range(-limit,limit+1):
  for dx in range(-limit,limit+1):
   p=shape+[dy,dx]
   if np.any(p<0) or (p[:,0]>=v.shape[0]).any() or (p[:,1]>=v.shape[1]).any():continue
   maskland=v[tuple(p.T)]
   lp=p[maskland]; idx=atlas[tuple(lp.T)]
   # preserve old actual hub separately; do not claim its relocation. Prefer shape covers own hub.
   own_hit=bool(np.any((lp[:,0]==ownhub[0])&(lp[:,1]==ownhub[1])))
   if require_hub and not own_hit:continue
   hubmask=other_hub_mask
   collision=[1] if hubmask[tuple(lp.T)].any() else []
   if collision:continue
   conflicts=int(((idx!=0)&(idx!=own)).sum())
   # rank land coverage first, conflict second, distance third; preserve exact orientation.
   results.append({'shift':[dy,dx],'overlap':int(maskland.sum()),'conflict':conflicts,'own_hub_in_shape':own_hit,'coords':lp,'total':len(shape),'other_hubs_in_shape':collision,'displacement':int(dy*dy+dx*dx)})
 results.sort(key=lambda q:(-q['overlap'],q['conflict'],q['displacement'],not q['own_hub_in_shape']))
 return results
def select_pair(v,limit,require_hub=False):
 a=shifts(v,'PAN',limit,require_hub); b=shifts(v,'CRI',limit,require_hub)
 # first label PAN, then search ranked CRI within top 250 to avoid overlapping placed reference footprint.
 # This is a bounded comparison, not global optimizer: enumerate best 120 alternatives each, plus zero shift candidate if present.
 if not a or not b:return None
 def subset(z):return z[:120]+[q for q in z if q['shift']==[0,0]][:1]
 best=None
 for x in subset(a):
  xi=set(q[0]*v.shape[1]+q[1] for q in x['coords'])
  for y in subset(b):
   if any(t in xi for t in (y['coords'][:,0]*v.shape[1]+y['coords'][:,1])):continue
   score=(x['overlap']+y['overlap'],-(x['conflict']+y['conflict']),-(x['displacement']+y['displacement']))
   if best is None or score>best[0]:best=(score,x,y)
 if best is None:return None
 out={}
 for key,q in zip(['PAN','CRI'],best[1:]):
  o=dict(q);p=o.pop('coords');idx=atlas[tuple(p.T)]
  o['existing_territory_overlap']={atlas_ids[int(k)]:int(n) for k,n in zip(*np.unique(idx,return_counts=True))}
  o['target_land_delta_from_existing']=int((idx==0).sum());o['coords']=p
  out[key]=o
 return out
# B no-coast pair ±60; C short local translation ±12. Mandatory no other hub hits and no overlap, preserve existing IDs/hubs unchanged in this diagnostic.
Bpair=select_pair(B,60);Cpair=select_pair(C,12);Bhub=select_pair(B,60,True);Chub=select_pair(C,12,True)
def clear(pair):
 return None if pair is None else {k:{kk:vv for kk,vv in v.items() if kk!='coords'} for k,v in pair.items()}
print('B pair',clear(Bpair));print('C pair',clear(Cpair));print('B hub pair',clear(Bhub));print('C hub pair',clear(Chub))
# Independent readback / provenance and patch outputs
best=np.load(D/'candidate-sensitivity-best.npz')
assert np.array_equal(C,best['land']) and np.array_equal(priority_channel,best['channel'])
check=[]
def ck(test,name):
 check.append({'check':name,'pass':bool(test)})
 if not test:raise AssertionError(name)
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
records={}
for name,v in [('base',base),('A',A),('B',B),('A_initial',A_initial),('C_initial',C_initial),('C',C)]:
 t=top(v)
 ck(t['north_south_land_separate_8'],name+' C4/C5 remain separate')
 ck(t['ocean_path_4_within_exact_cut'],name+' exact-cut 4-neighbor local ocean path')
 ck(all(i['same_component_only'] for i in t['island_preservation']),name+' all old cut islands exact cell set')
 ck(not t['changed_hubs'],name+' all397 hub land states unchanged')
 ck(not (base&~v).any(),name+' no old land removal')
 ck(not (v&~base&~cut).any(),name+' additions only within authored central_cut')
 overlap={}
 for q in ['PAN','CRI','COL','NIC','HND']:
  m=raw==codes.index(q)
  # raw COL may extend outside crop; whole country denominator from W105 audit, local count only separately noted.
  overlap[q]={'local_reference_cells':int(m.sum()),'local_land_overlap':int((m&v).sum()),'local_percent':round(100*(m&v).sum()/max(1,m.sum()),4),'new_land_cells_of_ref':int((m&v&~base).sum())}
 add=v&~base
 ck(np.all(atlas[add]==0),name+' new land not pre-owned in old atlas')
 records[name]={'physical_added_cells':int(add.sum()),'physical_removed_cells':int((base&~v).sum()),'physical_added_area_km2':float(add.sum()*4*np.pi*1250**2/(W*H)),'topology':t,'local_reference_overlap':overlap,
   'new_cells_by_raw_reference':{codes[int(k)]:int(n) for k,n in zip(*np.unique(raw[add],return_counts=True))}}
ck(records['C']['local_reference_overlap']['PAN']['local_land_overlap']==566,'preferred C PAN exact 566')
ck(records['C']['local_reference_overlap']['CRI']['local_land_overlap']==469,'preferred C CRI exact 469')
ck(records['C']['topology']['max_chebyshev_erosion_radius_cells']>=3,'preferred C path survives 3-cell erosion')
ck(np.array_equal(C,best['land']),'preferred final C equals independent sensitivity build')
changed=C!=base
yy,xx=np.where(changed)
np.savez_compressed(D/'preferred-patch.npz',rows=(yy+R0).astype(np.int32),cols=(xx+C0).astype(np.int32),land=C[changed],old_land=base[changed])
np.savez_compressed(D/'preferred-crop-patch.npz',rows=rs.astype(np.int32),cols=cs.astype(np.int32),land=C,changed_rows=(yy+R0).astype(np.int32),changed_cols=(xx+C0).astype(np.int32),changed_land=C[changed])
q=np.load(D/'preferred-patch.npz');read=basefull.copy();read[q['rows'],q['cols']]=q['land']
ck(np.array_equal(read,full_variant(C)),'sparse patch exact readback no external change')
# Optional shape proposal rasters explicitly distinct from atlas / physical patch.
refs={}
for tag,pair in [('B_joint_translation',Bpair),('C_local_joint_translation',Cpair),('B_joint_translation_own_hub_in_shape',Bhub),('C_joint_translation_own_hub_in_shape',Chub)]:
 refs[tag]=clear(pair)
 if pair:
  for code,r in pair.items():
   m=np.zeros_like(base)
   co=r['coords'];m[tuple(co.T)]=True
   refs[tag][code]['proposal_mask_npz_key']=tag+'_'+code
   refs[tag][code]['semantics']='translated reference land overlap only; not ownership or hub relocation'
   ck(r['overlap']==int(m.sum()),tag+' '+code+' exact translated mask count')
   ck(not r['other_hubs_in_shape'],tag+' '+code+' excludes other actual hub points')
   refs[tag][code]['mask_arr']=m
  ck(not (refs[tag]['PAN']['mask_arr']&refs[tag]['CRI']['mask_arr']).any(),tag+' two translated land reference masks disjoint')
masks={q['proposal_mask_npz_key']:q.pop('mask_arr') for p in refs.values() if p for q in p.values()}
np.savez_compressed(D/'reanchor-proposals.npz',rows=rs,cols=cs,**masks)
# Downstream impact: population sum on modified reference region not transferred, old owner 0.
P=np.load(S/'W105-population.npz');print('pop fields',[(k,P[k].shape,P[k].dtype) for k in P.files])
popchanged={}
for k in P.files:
 a=P[k]
 if a.shape==(H,W):
  popchanged[k]=int(np.sum(a[sl][changed]))
# Validate exact patch SHA and source hashes
validation={'status':'candidate_not_adopted','fixed_commit':'c11911dcc15f64ff192bb79a0d021e8840790541','compare_area':[R0,R1,C0,C1],'patch_form':'sparse paired global row,col,land values; crop companion provided','preferred_variant':'C','preferred_reason':'priority-aware 3-cell moat and 3-cell corridor radius, PAN≥75%, minimal regional footprint vs A; retain existing islands and sea/land separation; reference reanchor proposals only','old_C_historical_only':True,'checks':len(check),'passed':sum(x['pass'] for x in check),'failed':sum(not x['pass'] for x in check),'check_rows':check,'variants':records,'reanchors':refs,'W105_grid_values_on_new_land_not_reassigned':popchanged,'source_files':{str(p.name):sha(p) for p in [S/'effective-physical.npz',S/'reference-raster.npz',S/'world-map-draft-04.json',S/'W105-hubs.json',S/'W105-population.npz',D/'effective-atlas.npz',D/'atlas-review.json',D/'reference-summary.json',D/'earth-land.geojson']},'patch_sha256':sha(D/'preferred-patch.npz'),'crop_patch_sha256':sha(D/'preferred-crop-patch.npz'),'source_ref_raw_cut':'R03 central_cut author polygon transformed with source warp','not_verified':['geology','depth/navigation','climate/water/soil','population redistribution','territorial ownership/rights','routes/transport','legal or formal adoption','runtime']}
(D/'validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2)+'\n')
print('FINAL',len(check),sum(x['pass'] for x in check),validation['patch_sha256'],clear(Cpair))
