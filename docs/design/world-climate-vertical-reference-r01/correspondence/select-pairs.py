#!/usr/bin/env python3
"""Geometry-only paired reference selection. No climate values loaded."""
import json,hashlib,math,argparse
from pathlib import Path
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from scipy.optimize import root
from PIL import Image,ImageDraw
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=Path(__file__).parent);a=p.parse_args();o=a.out
s=Path('/tmp/livs-w110-shared');old=Path('/tmp/livs-w113-reference-surface');geo=Path('/tmp/livs-w113-surface-src/ne_110m_land.geojson');groups=Path('/tmp/livs-w110-regions/groups.json');frozen=Path('/tmp/livs-w113-regions/regional-verification.json')
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def hasharr(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
W,H=3000,1500
def xy(lo,la):return (lo+180)/360*W,(1-np.sin(np.radians(la)))*H/2
def xyz(lo,la):
 lo,la=np.broadcast_arrays(np.radians(lo),np.radians(la));return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
def ll(r,c,center=True):return (c+(.5 if center else 0))*360/W-180,np.degrees(np.arcsin(1-2*(r+(.5 if center else 0))/H))
def arc(ch,R):return 2*R*np.arcsin(np.clip(ch/2,0,1))
def dist(lo,la,target,R):return arc(np.linalg.norm(xyz(lo,la)-xyz(*target),axis=-1),R)
def source(lo,la):
 x=lo/180;y=np.sin(np.radians(la));a=(x+.035*np.sin(np.pi*y*1.4)+.035*np.cos(np.pi*x-y*2)*(1-y*y)+.009*np.sin(3*np.pi*x+y*2)*(1-y*y)+1)%2-1
 b=y+(1-y*y)*(.038*np.sin(np.pi*x+y*1.5)-.025*np.cos(2*np.pi*x-y*2)+.008*np.sin(3*np.pi*x+y*2))
 return a*180,np.degrees(np.arcsin(np.clip(b,-1,1)))
def nearest_rc(lo,la):
 x,y=xy(lo,la);return np.clip(np.rint(y).astype(int),0,H-1),np.rint(x).astype(int)%W
def native_rc(lo,la):
 x,y=xy(lo,la);return np.clip(np.floor(y).astype(int),0,H-1),np.floor(x).astype(int)%W
im=Image.new('L',(W,H),0);dr=ImageDraw.Draw(im)
for f in read(geo)['features']:
 for j,q in enumerate(f['geometry']['coordinates']):dr.polygon([xy(*v) for v in q],fill=1 if j==0 else 0)
earth=np.asarray(im,dtype=bool).copy();assert sha(geo)=='9e0729ee253ca7d7a5c4ae9395fb1902264c5377c52e224d13dd85010e2835d9';assert hasharr(earth)==read(old/'quality-review.json')['source_land_raster_decoded_SHA256']
t=np.load(s/'combined-land-topology.npz');land=t['landmask'];sea=t['largest_ocean_4near'];z=np.fromfile('/tmp/livs-w111-terrain-work/D-height_m.bin',dtype='<i2').reshape(H,W);assert hasharr(z)=='c190ef4dce6cdb4a780e3579ec3ee37e60656226a87c62f5df72ffd5205463ff'
territory=np.load(s/'territorial-allocation-W108.npz')['territorial_index_candidate'];G=read(groups)['groups'];d=read(frozen)['comparison'][0]['broad_17_plus_5']['sites'];anchors={q['id']:q for q in read(s/'calibration-review.json')['candidate']};b={q['id']:q['coarse_cells'] for q in d};orig={q['id']:q for q in read(old/'seasonal-reference.json')}
def shore(mask,op):return (ndimage.maximum_filter(mask,size=3,mode=('nearest','wrap'))!=ndimage.minimum_filter(mask,size=3,mode=('nearest','wrap')))&op
def tree(mask,center):
 r,c=np.where(mask);return cKDTree(xyz(*ll(r,c,center)))
earthSea=tree(shore(earth,~earth),False);earthLand=tree(shore(earth,earth),False)
modelSea=tree(shore(sea,sea),True)
# Exact native-index warp of R03, not center warp. Separately calculate display coordinates.
r,c=np.where(land);lo,la=ll(r,c);es,et=source(*ll(r,c,False));ec,el=source(lo,la);er,ex=nearest_rc(es,et);cr,cx=nearest_rc(ec,el)
sourceflag=earth[er,ex];centerflag=earth[cr,cx];strict=sourceflag&centerflag
cid=r*W+c;coarse=(r//5)*600+c//5
h=z[r,c]
def mcoast(ii):return arc(modelSea.query(xyz(lo[ii],la[ii]))[0],1250.)
def ecoast(ii):return arc(earthSea.query(xyz(es[ii],et[ii]))[0],6371.)
def pair(i,origTarget,worldTarget,pid,kind):
 return dict(id=pid,kind=kind,native_cell_id=int(cid[i]),native_row_col=[int(r[i]),int(c[i])],coarse_cell_id=int(coarse[i]),territorial_index=int(territory[r[i],c[i]]),model_native_land=bool(land[r[i],c[i]]),model_native_height_m=int(h[i]),livs_lon_lat=[float(lo[i]),float(la[i])],livs_grid_node_lon_lat=list(map(float,ll(r[i],c[i],False))),earth_lon_lat=[float(es[i]),float(et[i])],earth_center_warp_lon_lat=[float(ec[i]),float(el[i])],earth_raster_row_col=[int(er[i]),int(ex[i])],earth_center_raster_row_col=[int(cr[i]),int(cx[i])],earth_raster_land=bool(sourceflag[i]),earth_center_raster_land=bool(centerflag[i]),source_distance_from_original_earth_km=float(dist(es[i],et[i],origTarget,6371.)),model_distance_from_original_livs_km=float(dist(lo[i],la[i],worldTarget,1250.)),source_dist_to_nearest_sea_raster_km=float(ecoast(i)),model_dist_to_nearest_ocean_raster_km=float(mcoast(i)),source_coastal_caution=bool(ecoast(i)<100))
rows=[];new=[]
for name in ['C5-S','C7-C']:
 world=anchors[name]['lon_lat'];earth0=orig[name]['earth_lon_lat'];ds=dist(lo,la,world,1250.);de=dist(es,et,earth0,6371.)
 base=(ds<=anchors[name]['radius_km'])&np.isin(coarse,b[name])
 q=np.flatnonzero(base&strict)
 if name=='C5-S':geoMask=(es>=-70)&(es<=-55)&(et>=-46)&(et<=-34)&(h<=1000);ok=np.flatnonzero(base&strict&geoMask);fallback=np.flatnonzero(strict&geoMask&(la>=-46)&(la<=-34))
 else:
  geoMask=(et<=-60)&(h<=500)&(la<=-60)&(la>=-80)
  qa=np.flatnonzero(strict&geoMask);qc=qa[(mcoast(qa)<=20)&(ecoast(qa)<=100)];mask=np.zeros_like(strict);mask[qc]=True;ok=np.flatnonzero(base&mask);fallback=qc
 sel=None;alt=None
 if len(ok):
  i=int(ok[np.lexsort((cid[ok],de[ok],ds[ok]))[0]]);sel=pair(i,earth0,world,name+'-PAIR-02','supplemental_same_frozen_circle_and_native_source_land');new.append(sel)
 elif len(fallback):
  i=int(fallback[np.lexsort((cid[fallback],ds[fallback],de[fallback]))[0]]);alt=pair(i,earth0,world,name+'-ALT-02','separate_geographic_motif_pair_OUTSIDE_or_ineligible_frozen_circle');new.append(alt)
 rows.append(dict(original_id=name,original_W113={'earth_lon_lat':earth0,'livs_lon_lat':world,'coastline_QA':orig[name]['coastline_QA'],'quality_flags':orig[name]['quality_flags'],'retained_excluded':True},frozen_radius_livs_km=anchors[name]['radius_km'],frozen_coarse_count=len(b[name]),native_land_in_frozen_circle=int(base.sum()),strict_both_source_land_in_circle=len(q),eligible_geometry_candidates=len(ok),nearest_eligible_pair=sel,separate_alternative=alt))
# Earth Muscat continuous inverse; roots only within local neighborhood. Request original retained.
name='OMN';earth0=orig[name]['earth_lon_lat'];inv=root(lambda x: np.array(source(*x))-earth0, np.asarray(earth0));assert inv.success and np.max(np.abs(inv.fun))<1e-8
world=inv.x.tolist();rr,cc=native_rc(*world);ds=dist(lo,la,world,1250.);de=dist(es,et,earth0,6371.);base=np.isin(cid,G['OMN']['cell_ids']);assert base.sum()==2954
q=np.flatnonzero(base&strict&(h<=200));qa=q[mcoast(q)<=20];ok=qa[de[qa]<=100];sel=None;alt=None
if len(ok):
 i=int(ok[np.lexsort((cid[ok],ds[ok],de[ok]))[0]]);sel=pair(i,earth0,world,'OMN-MUSCAT-PAIR-02','supplemental_same_OMN_territory_geo_motif_pair');new.append(sel)
elif len(qa):
 i=int(qa[np.lexsort((cid[qa],ds[qa],de[qa]))[0]]);alt=pair(i,earth0,world,'OMN-MUSCAT-ALT-02','separate_nearest_OMN_geo_motif_pair_outside100km');new.append(alt)
rows.append(dict(original_id='OMN-MUSCAT',original_W113={'earth_lon_lat':earth0,'original_livs_lon_lat':None,'coastline_QA':orig[name]['coastline_QA'],'quality_flags':orig[name]['quality_flags'],'retained_excluded_as_location_pair':True},computed_inverse_livs_lon_lat=world,inverse_residual_degree=np.max(np.abs(inv.fun)).item(),inverse_native_containing_row_col=[int(rr),int(cc)],inverse_native_cell_id=int(rr*W+cc),inverse_native_LIVS_land=bool(land[rr,cc]),inverse_native_Territorial_index=int(territory[rr,cc]),frozen_country_cells=int(base.sum()),strict_both_land_lowland_coastal_candidates=len(qa),eligible_geometry_candidates=len(ok),nearest_eligible_pair=sel,separate_alternative=alt))
result=dict(status='geometry-only pre-NASA selection; original correspondence exclusions permanent, no W110 gates changed',frozen_inputs_sha256={str(f):sha(f) for f in [geo,groups,frozen,s/'combined-land-topology.npz',s/'territorial-allocation-W108.npz',old/'seasonal-reference.json',o/'selection-contract.md']},source_raster_decoded_sha256=hasharr(earth),native_height_decoded_sha256=hasharr(z),R03_integer_grid_path='R03 original warp of native r,c not r+.5,c+.5; rint nearest source raster; both exact index and center-warp land required',R04_C6_shift_applies=False,rows=rows)
(o/'pair-selection.json').write_text(json.dumps(result,indent=2)+'\n')
(o/'sites.json').write_text(json.dumps(new,indent=2)+'\n')
for q in rows: print(q['original_id'],'eligible',q['eligible_geometry_candidates'],'pair',q['nearest_eligible_pair'],'alternative',q['separate_alternative'])
