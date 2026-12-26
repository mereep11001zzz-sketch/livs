#!/usr/bin/env python3
"""Combine reversible regional patches; assess global land/ocean topology and raw geographic feature overlap.
No sovereignty, bathymetry, navigation, geographic adoption or climate recalculation.
Usage: python build-global.py SOURCE_DIR DESIGN_ROOT OUT_DIR PATCH1 PATCH2 PATCH3
"""
import sys,json,hashlib,math
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
S,D,O=map(Path,sys.argv[1:4]); files=list(map(Path,sys.argv[4:]));O.mkdir(parents=True,exist_ok=True)
R=1250.; H,W=1500,3000; area=4*np.pi*R*R/(H*W)
phys=np.load(S/'effective-physical.npz');old=phys['landmask'];ocean=phys['oceanmask']
atlas=np.load(D/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index']
hubs=json.load(open(S/'W105-hubs.json'));pop=np.load(S/'W105-population.npz')
checks={}
def ck(k,condition):
 checks[k]=bool(condition)
 if not condition:raise AssertionError(k)
ck('shape',old.shape==ocean.shape==atlas.shape==(H,W))
ck('old land matches atlas incl special',np.array_equal(atlas>0,old))
ck('old decoded land SHA',hashlib.sha256(old.tobytes()).hexdigest()=='0a14fa40da75828416592a1c593a9859f3bb003083916b87c0585e002f6efcb6')
ck('old ocean SHA',hashlib.sha256(ocean.tobytes()).hexdigest()=='ca7e3535f312b0866187a4da7016559075558b4258c7c645fa89b68ce1dc8eb6')
ck('W105 pop SHA',hashlib.sha256((S/'W105-population.npz').read_bytes()).hexdigest()=='03077c0aa46a85593eac6bcd6e66a81c34e904bebfca46d7d0134be40b9122e6')
new=old.copy();touched=np.zeros(old.shape,bool);rd=[];patches=[]
for p in files:
 a=np.load(p);rr=np.asarray(a['rows']);cc=np.asarray(a['cols']);ll=np.asarray(a['land']);key=p.parent.name+'/'+p.name
 ck(key+' coordinate axes',rr.ndim==cc.ndim==1 and np.issubdtype(rr.dtype,np.integer) and np.issubdtype(cc.dtype,np.integer) and np.all((0<=rr)&(rr<H)) and np.all((0<=cc)&(cc<W)))
 if ll.ndim==2:
  ck(key+' rectangular shape',ll.shape==(len(rr),len(cc)))
  rr,cc=np.meshgrid(rr,cc,indexing='ij')
 else:ck(key+' sparse shape',ll.ndim==1 and rr.shape==cc.shape==ll.shape)
 rr=rr.ravel().astype(np.int32);cc=cc.ravel().astype(np.int32);ll=ll.ravel()
 ck(key+' valid land',np.all((ll==0)|(ll==1)) and len(np.unique(rr*W+cc))==len(rr))
 ll=ll.astype(bool);changed=old[rr,cc]!=ll
 if 'changed_mask' in a:
  ck(key+' declared changes match',np.array_equal(a['changed_mask'].ravel(),changed))
 if 'original_land' in a:
  ck(key+' declared old land equal',np.array_equal(a['original_land'].ravel(),old[rr,cc]))
 rr=rr[changed];cc=cc[changed];ll=ll[changed]
 ck(key+' no regional overlap',not touched[rr,cc].any())
 touched[rr,cc]=True;new[rr,cc]=ll
 rd.append({'patch':p.parent.name+'/'+p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'changes':len(rr),'added':int(ll.sum()),'removed':int((~ll).sum()),'bounding_box_inclusive':[int(rr.min()),int(rr.max()),int(cc.min()),int(cc.max())] if len(rr) else None})
 patches.append((rr,cc,ll))
ck('no outside edits',np.array_equal(touched,old!=new))
added=new&~old;removed=old&~new
# Physically isolate fresh water from ocean: 4-neighbor and explicit longitude seam merge.
def wrap_labels(mask):
 lab,num=ndi.label(mask,structure=ndi.generate_binary_structure(2,1)); parents=np.arange(num+1,dtype=np.int32)
 def find(a):
  while parents[a]!=a:
   parents[a]=parents[parents[a]];a=parents[a]
  return int(a)
 for a,b in zip(lab[:,0],lab[:,-1]):
  if a and b:
   x,y=find(a),find(b)
   if x!=y:parents[y]=x
 for i in range(1,num+1):parents[i]=find(i)
 return parents[lab]
old_water=wrap_labels(~old);new_water=wrap_labels(~new)
old_big=int(np.argmax(np.bincount(old_water[old_water>0])));new_big=int(np.argmax(np.bincount(new_water[new_water>0])))
old_ocean4=old_water==old_big;new_ocean4=new_water==new_big
oldland=wrap_labels(old);newland=wrap_labels(new)
far_water=(~old)&(~new)&(~touched);ocean_reclass=(old_ocean4!=new_ocean4)&far_water
def geo_cell(lon,lat):
 x=int((lon+180)/360*W)%W;y=min(H-1,max(0,int((1-np.sin(np.radians(lat)))*H/2)));return y,x
anchors=json.load(open(S/'world-map-draft-04.json'))['labels_lon_lat']
anchor_data={}
for k,(lo,la) in anchors.items():
 y,x=geo_cell(lo,la)
 # Some published anchor coordinates are visual label centers, seek nearest actual land within 8 cells if required, and log exact chosen cell.
 if not old[y,x]:
  y0,y1=max(0,y-8),min(H,y+9);x0,x1=max(0,x-8),min(W,x+9)
  pts=np.argwhere(old[y0:y1,x0:x1])
  if not len(pts):raise ValueError('No land near '+k)
  pts+=np.array([y0,x0]);z=np.argmin(((pts-[y,x])**2).sum(axis=1));y,x=map(int,pts[z])
 anchor_data[k]={'cell_id':int(y*W+x),'old_component':int(oldland[y,x]),'new_component':int(newland[y,x]),'land_retained':bool(new[y,x])}
ck('all seven anchors remain on land',all(a['land_retained'] for a in anchor_data.values()))
pairs=[]
for k,a in anchor_data.items():
 for j,b in anchor_data.items():
  if k<j:pairs.append({'a':k,'b':j,'old_connected':a['old_component']==b['old_component'],'new_connected':a['new_component']==b['new_component']})
ck('global land share 35-40%',35<=100*new.mean()<=40)
# No need to fail comparison for connection differences: flag and show. Do not adopt.
# Raw R03 warp for affected regions only; Australia relocated elsewhere, so global references outside three regions cannot be evaluated by this raw warp.
ref= np.load(S/'reference-raster.npz')['source']
yy,xx=np.mgrid[0:H,0:W];xn=xx/W*2-1;yn=1-yy/H*2
xsrc=(xn+.035*np.sin(np.pi*yn*1.4)+.035*np.cos(np.pi*xn-yn*2)*(1-yn**2)+.009*np.sin(3*np.pi*xn+yn*2)*(1-yn**2)+1)%2-1
ysrc=yn+(1-yn**2)*(.038*np.sin(np.pi*xn+yn*1.5)-.025*np.cos(2*np.pi*xn-yn*2)+.008*np.sin(3*np.pi*xn+yn*2))
sy=np.clip(np.rint((1-ysrc)*H/2).astype(int),0,H-1);sx=np.rint((xsrc+1)*W/2).astype(int)%W
raw=ref[sy,sx];codes=json.load(open(D/'world-borders-r01/reference-summary.json'))['codes']
audit=json.load(open(S/'W105-natural-audit.json'));low={r['code']:r for r in audit['low_overlap_lt75_source_codes']}
features=json.load(open(D/'world-borders-r01/earth-country-geometry-reference.json'))['features']
result=[]
for code in codes[1:]:
 ix=codes.index(code);m=raw==ix;count=int(m.sum());before=int((m&old).sum());after=int((m&new).sum());a=int((m&added).sum());b=int((m&removed).sum())
 if code in low or a or b:
  ck('reference conservation '+code,after==before+a-b)
  if code in low:ck('raw denominator '+code,count==low[code]['warped_cells_before_land_mask'])
  result.append({'code':code,'name_source':features[ix-1]['properties'].get('name',features[ix-1]['properties'].get('name_en',code)),'W105_R03_overlap_pct':low.get(code,{}).get('R03_land_overlap_pct'), 'raw_warp_cells':count,'W106_old_physical_overlap_cells':before,'W106_candidate_overlap_cells':after,'added_reference_cells':a,'removed_reference_cells':b,'old_overlap_pct':round(100*before/count,5) if count else None,'candidate_overlap_pct':round(100*after/count,5) if count else None})
hub_losses=[h for h in hubs if removed.ravel()[h['cell_id']]]
old_height=np.load(S/'elevation-W51.npz')['height_m'].copy()
local=np.load(D/'world-minashiro-r01/island-patch.npz');y0,y1,x0,x1=local['crop'];old_height[y0:y1,x0:x1]=local['height_m']
def ht_stats(mask):
 a=old_height[mask]
 return {'n':int(a.size),'old_min_m':int(a.min()) if a.size else None,'old_max_m':int(a.max()) if a.size else None,'old_median_m':float(np.median(a)) if a.size else None,'old_below_sea_level_cells':int((a<0).sum()),'old_at_or_above_sea_level_cells':int((a>=0).sum()),'new_elevation_assigned':False}

v={'old_land_cells':int(old.sum()),'new_land_cells':int(new.sum()),'land_pct_old':100*old.mean(),'land_pct_candidate':100*new.mean(),'added_cells':int(added.sum()),'removed_cells':int(removed.sum()),'cell_area_km2':area,'added_area_km2':float(added.sum()*area),'removed_area_km2':float(removed.sum()*area),'old_ocean_4connected_cells':int(old_ocean4.sum()),'new_ocean_4connected_cells':int(new_ocean4.sum()),'baseline_oceanmask_difference_from_4connected':int((ocean!=old_ocean4).sum()),'unchanged_water_ocean_classification_changed_cells':int(ocean_reclass.sum()),'unchanged_water_ocean_classification_changed_cell_ids_first10000':np.flatnonzero(ocean_reclass).tolist()[:10000],'added_land_old_height_diagnostic':ht_stats(added),'removed_land_old_height_diagnostic':ht_stats(removed),'old_land_component_count':len(np.unique(oldland[oldland>0])),'new_land_component_count':len(np.unique(newland[newland>0])),'land_anchor_pairs_changed':sum(p['old_connected']!=p['new_connected'] for p in pairs),'anchors':anchor_data,'anchor_pairs':pairs,'W105_hubs_removed':[{k:h[k] for k in ('hub_id','country_id','cell_id')} for h in hub_losses],'W105_urban_on_removed':int(pop['urban_population'][removed].sum()),'W105_rural_on_removed':int(pop['rural_population'][removed].sum()),'patches':rd,'reference_comparison':result,'checks':checks,'passed':len(checks),'failed':0,'candidate_only':True,'actual_depth_or_climate_calculated':False,'territorial_changes_adopted':False}
rr,cc=np.where(touched);np.savez_compressed(O/'combined-land-patch.npz',rows=rr.astype(np.int32),cols=cc.astype(np.int32),land=new[rr,cc])
# Provide sparse changes and local derived ocean classification only as topology diagnosis; preserve authoritative original separate.
np.savez_compressed(O/'combined-land-topology.npz',landmask=new,largest_ocean_4near=new_ocean4)
rr2,cc2=np.where(touched|(ocean!=new_ocean4));np.savez_compressed(O/'combined-impact-patch.npz',rows=rr2.astype(np.int32),cols=cc2.astype(np.int32),land=new[rr2,cc2],ocean=new_ocean4[rr2,cc2])
(O/'global-review.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
print({k:v[k] for k in ['added_cells','removed_cells','land_pct_candidate','land_anchor_pairs_changed','unchanged_water_ocean_classification_changed_cells','W105_hubs_removed','W105_urban_on_removed','W105_rural_on_removed','passed']})
