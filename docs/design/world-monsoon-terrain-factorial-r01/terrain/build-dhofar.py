#!/usr/bin/env python3
"""WORLD111 native L→D relief experiment from geographic motifs, not a real DEM."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
S=Path(sys.argv[1]);W108=Path(sys.argv[2]);HUB=Path(sys.argv[3]);O=Path(sys.argv[4]);Wk=Path(sys.argv[5]);O.mkdir(exist_ok=True,parents=True);Wk.mkdir(exist_ok=True,parents=True)
H,W=1500,3000;CH,CW=300,600;R=1250.
sha=lambda a:hashlib.sha256(a.tobytes()).hexdigest();fh=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=np.load(S/'elevation-candidate.npz');c=old['height_m'].copy();oldL=old['landmask'].copy();p=np.load(S/'island-patch.npz');a,b,d,e=p['crop'];c[a:b,d:e]=p['height_m'];oldL[a:b,d:e]=p['landmask']
t=np.load(S/'combined-land-topology.npz');L=t['landmask'];oc=t['largest_ocean_4near'];added=L&~oldL
p=np.load(S/'terrain-C-patch.npz');c[p['rows'],p['cols']]=p['height_m'];l=c.copy();p=np.load(S/'L-from-C-height-patch.npz');l.ravel()[p['cell_id']]=p['height_m']
j=json.load(open(S/'L-review.json'));assert sha(l)==j['native_height_sha256']
owner=np.load(S/'territorial-allocation-W108.npz');ownerkeys=owner.files
# Exact same atlas input, only heights change; operation never writes atlas.
hubs=json.load(open(HUB));hub_ids=np.array([h['cell_id'] for h in hubs]);assert len(hub_ids)==397 and L.ravel()[hub_ids].all()
rr,cc=np.mgrid[425:650,1760:1950];xn=cc/W*2-1;yn=1-2*rr/H
# EXACT W107 R03 forward warp mapping native design cells to source reference.
xsrc=(xn+.035*np.sin(np.pi*yn*1.4)+.035*np.cos(np.pi*xn-yn*2)*(1-yn**2)+.009*np.sin(3*np.pi*xn+yn*2)*(1-yn**2)+1)%2-1
ysrc=yn+(1-yn**2)*(.038*np.sin(np.pi*xn+yn*1.5)-.025*np.cos(2*np.pi*xn-yn*2)+.008*np.sin(3*np.pi*xn+yn*2))
# Continuous warp for smooth shape, original sampled integer mapping for identity/group diagnostics.
lo=xsrc*180;la=np.degrees(np.arcsin(np.clip(ysrc,-1,1)))
def lonlat(y,x):return (x+.5)*360/W-180,np.degrees(np.arcsin(1-2*(y+.5)/H))
def xyz(lo,la):
 lo,la=np.broadcast_arrays(np.radians(lo),np.radians(la));return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
def arc(d):return 2*R*np.arcsin(np.clip(d/2,0,1))
def smooth(t):t=np.clip(t,0,1);return t*t*(3-2*t)
native_xyz=xyz(*lonlat(rr,cc));oy,ox=np.where(oc[350:730,1660:2040]);oy+=350;ox+=1660
ocean_tree=cKDTree(xyz(*lonlat(oy,ox)))
dist_o=arc(ocean_tree.query(native_xyz.reshape(-1,3),workers=2)[0]).reshape(rr.shape)
oy,ox=np.where(oldL[350:730,1660:2040]);oy+=350;ox+=1660
oldtree=cKDTree(xyz(*lonlat(oy,ox)));dist_old=arc(oldtree.query(native_xyz.reshape(-1,3),workers=2)[0]).reshape(rr.shape)
# Authorial guides inferred from published regional geography (not measured coordinates nor DEM):
# Jabal Qamar (W) / Jabal al Qara (center; approx 700–900m) / Jabal Samhan (E; higher).
# Earth reference arc length 200–290km becomes ~40–57km at radius 1250; preserve altitude design scale.
ridge_lon=np.array([52.15,52.65,53.0,53.45,53.9,54.2,54.55,54.95,55.35,55.75,56.10])
ridge_lat=np.array([16.80,16.88,17.02,17.15,17.28,17.30,17.25,17.17,17.16,17.22,17.40])
ridge_h=np.array([0,780,1120,1020,820,850,960,1450,1230,700,0])
center=np.interp(lo,ridge_lon,ridge_lat);amp=np.interp(lo,ridge_lon,ridge_h)
# Center line signed source northward profile on LIVS sphere: narrow steep windward side,
# 3–5km coastal lowlands, 3–6km plateau summit, gradually declining inland Nejd-like plateau.
north=np.radians(la-center)*R
shape=smooth((north+5.2)/5.2)*(1-.32*smooth((north-2)/11))*(1-smooth((north-13)/20))
# Modest along/ridge undulation only; no invented stream/sinkhole, bed geology or DEM detail.
micro=1+.035*np.cos(np.radians((lo-54.1)*180))*np.cos(np.radians((la-17.3)*210))
coast=smooth((dist_o-1.2)/4.8)
seam=smooth((dist_old-1.2)/7.0)
relief=amp*shape*micro*coast*seam
# Never change prior original land, sea, Hajar, W71, existing hub centers; only W106 recovered land.
eligible=added[rr,cc]&(lo>ridge_lon[0])&(lo<ridge_lon[-1])&(north<33)&(north>-5.2)
delta=np.rint(relief).astype('i4');delta[~eligible]=0
D=l.copy();D[rr,cc]=np.minimum(8499,l[rr,cc].astype('i4')+delta).astype('i2')
assert np.array_equal(D[~L],l[~L]) and np.array_equal(D[oldL],l[oldL]) and np.array_equal(D.ravel()[hub_ids],l.ravel()[hub_ids]) and np.all(D[L]>0)
assert np.array_equal(D[~added],l[~added]);assert int((D!=l).sum())>50
for name,v,base in [('D-from-L',D,l),('D-from-C',D,c)]:
 ids=np.flatnonzero(v.ravel()!=base.ravel()).astype('i4');p=O/(name+'-height-patch.npz');np.savez_compressed(p,cell_id=ids,height_m=v.ravel()[ids])
 rv=base.ravel().copy();q=np.load(p);rv[q['cell_id']]=q['height_m'];assert np.array_equal(rv,v.ravel())
D.tofile(Wk/'D-height_m.bin')
# exact predeclared W110 sample identities and resulting native/coarse elevations; no weather results involved.
geo=json.load(open(W108/'transect-geometry.json'));assert geo['native_height_sha256']==sha(l)
agg=lambda v:np.where(L,v,0).reshape(CH,5,CW,5).mean((1,3))/np.maximum(L.reshape(CH,5,CW,5).mean((1,3)),1e-12)
hc=agg(l);hd=agg(D)
tran={}
for name,g in geo['groups'].items():
 samples=[]
 for p in g['samples']:
  i=p['native_cell_id'];y,x=divmod(i,W)
  samples.append({**p,'L_height_m':p['height_m'],'D_height_m':int(D.ravel()[i]) if L.ravel()[i] or oc.ravel()[i] else None,'L_coarse_mean_land_m':float(hc[y//5,x//5]),'D_coarse_mean_land_m':float(hd[y//5,x//5])})
 lm=np.array([p['medium']=='land' for p in samples]);assert lm.any()
 tran[name]={'L_native_max_land_m':max(p['L_height_m'] for p in samples if p['medium']=='land'),'D_native_max_land_m':max(p['D_height_m'] for p in samples if p['medium']=='land'),'changed_points':sum(p['D_height_m']!=p['L_height_m'] for p in samples),'samples':samples}
assert tran['Hajar']['changed_points']==0
mask=D!=l;ys,xs=np.where(mask);delt=(D.astype('i4')-l.astype('i4'))[mask];newz=D[mask]
# Native spherical neighbor physical slope test on affected land, no claim of model navigation.
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);ew=2*R*np.arcsin(np.cos(lat)*np.sin(np.pi/W));ns=R*np.abs(np.diff(lat))
def slopes(v):
 es=[]
 for dy,dx in [(0,1),(1,0)]:
  mm=L&np.roll(L,(-dy,-dx),(0,1))&(mask|np.roll(mask,(-dy,-dx),(0,1)))
  if dy:mm[-1]=False
  y,x=np.where(mm);es.append(np.abs(v[y,x].astype('i4')-v[y+dy,(x+dx)%W].astype('i4'))/(ns[y] if dy else ew[y])/10)
 return np.concatenate(es)
def q(a):return {'n':int(a.size),'min':float(a.min()),'p50':float(np.median(a)),'p95':float(np.percentile(a,95)),'max':float(a.max())}
# Closest distance of modified cell centers to hub centers, no new position.
hh=np.array(hub_ids);hy,hx=np.divmod(hh,W);dd,ii=cKDTree(xyz(*lonlat(hy,hx))).query(xyz(*lonlat(ys,xs)),workers=1);dd=arc(dd);at=int(np.argmin(dd))
# Coarse maximum directional height difference vs mean is a diagnostic only: no new atmospheric equation in D.
bmask=mask.reshape(CH,5,CW,5).any((1,3))
coarsemax=np.max(np.where(L,D,0).reshape(CH,5,CW,5),axis=(1,3))
metrics={'native_height_hashes':{'C':sha(c),'L':sha(l),'D':sha(D)},'land_mask_sha256':sha(L),'ocean_mask_sha256':sha(oc),'atlas_sha256':fh(S/'territorial-allocation-W108.npz'),'atlas_fields':ownerkeys,'old_land_unchanged':int(oldL.sum()),'all_397_hub_heights_preserved':True,'nearest_hub_to_changed_cell':{'id':hubs[int(ii[at])]['hub_id'],'distance_km':float(dd[at])},'new_relief_cells':int(mask.sum()),'new_relief_area_km2':float(mask.sum()*4*np.pi*R**2/(H*W)),'changed_native_height_delta_m':q(delt),'changed_native_final_height_m':q(newz),'changed_coarse_climate_cells':int(bmask.sum()),'changed_coarse_mean_land_height_delta_m':q((hd-hc)[bmask]),'changed_coarse_subgrid_max_minus_mean_D_m':q((coarsemax-hd)[bmask]),'native_coarse_land_edge_gradient_pct_L':q(slopes(l)),'native_coarse_land_edge_gradient_pct_D':q(slopes(D)),'source_hashes':{str(p.name):fh(p) for p in [S/'elevation-candidate.npz',S/'island-patch.npz',S/'combined-land-topology.npz',S/'terrain-C-patch.npz',S/'L-from-C-height-patch.npz',HUB,W108/'transect-geometry.json']},'patch_hashes':{n:fh(O/n) for n in ['D-from-L-height-patch.npz','D-from-C-height-patch.npz']},'ridge_design_guides':{'source_lon_deg':ridge_lon.tolist(),'source_lat_deg':ridge_lat.tolist(),'uplift_m':ridge_h.tolist(),'south_face_width_livs_km':5.2,'plateau_decline_start_km_north':2,'plateau_fade_end_km_north':33,'coast_and_old_seam_fade':'native spherical center distance; coast 1.2–6km, old seam 1.2–8.2km'},'transects':tran}
(O/'terrain-review.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+'\n')
np.savez_compressed(O/'D-coarse-diagnostic.npz',rows=np.where(bmask)[0].astype('i2'),cols=np.where(bmask)[1].astype('i2'),L_mean_m=hc[bmask],D_mean_m=hd[bmask],D_max_m=coarsemax[bmask])
print(json.dumps({k:v for k,v in metrics.items() if k!='transects'},ensure_ascii=False,indent=2));print({k:{kk:vv for kk,vv in v.items() if kk!='samples'} for k,v in tran.items()})
