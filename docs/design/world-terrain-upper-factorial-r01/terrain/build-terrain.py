#!/usr/bin/env python3
"""Actual GMT relief-derived regional blend; no climate input is read."""
import sys,pathlib,json,hashlib,os,ctypes as C, numpy as np
from scipy.spatial import cKDTree
from scipy.interpolate import RegularGridInterpolator
BASE=pathlib.Path(__file__).resolve().parent; P=pathlib.Path(os.environ.get('E_OUTPUT',str(BASE)));P.mkdir(parents=True,exist_ok=True); WORK=pathlib.Path(sys.argv[1]); S=pathlib.Path(sys.argv[2])
W,H=3000,1500;R=1250.
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def hsh(a):return hashlib.sha256(a.tobytes()).hexdigest()
def xyz(lo,la):
 a,b=np.radians(lo),np.radians(la);return np.stack([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)],axis=-1)
def distance(a,b): return 2*R*np.arcsin(np.minimum(1,np.linalg.norm(a-b,axis=-1)/2))
def ramp(d,a,b):return np.where(d<=a,1.,np.where(d>=b,0.,.5+.5*np.cos(np.pi*(d-a)/(b-a))))
# libnetcdf reads packed original data with scale, no external Python dependency
def readgrid(file):
 n=C.CDLL('libnetcdf.so.22');nc=C.c_int()
 def ok(x):assert x==0,x
 ok(n.nc_open(str(file).encode(),0,C.byref(nc)))
 names={};meta={}
 for name in ['lon','lat','z']:
  vid=C.c_int();ok(n.nc_inq_varid(nc,name.encode(),C.byref(vid)))
  nd=C.c_int();ok(n.nc_inq_varndims(nc,vid,C.byref(nd)));di=(C.c_int*nd.value)();ok(n.nc_inq_vardimid(nc,vid,di))
  shape=[]
  for d in di:
   l=C.c_size_t();ok(n.nc_inq_dimlen(nc,d,C.byref(l)));shape.append(l.value)
  a=np.empty(shape,np.float64);ok(n.nc_get_var_double(nc,vid,C.c_void_p(a.ctypes.data)))
  sf=C.c_double(1);rv=n.nc_get_att_double(nc,vid,b'scale_factor',C.byref(sf));sf=sf.value if rv==0 else 1.
  off=C.c_double(0);rv=n.nc_get_att_double(nc,vid,b'add_offset',C.byref(off));off=off.value if rv==0 else 0.
  missing=C.c_double(-32768);rv=n.nc_get_att_double(nc,vid,b'_FillValue',C.byref(missing));m=missing.value if rv==0 else None
  if m is not None:a[a==m]=np.nan
  a=a*sf+off;names[name]=a;meta[name]={'shape':shape,'scale_factor':sf,'offset':off,'fillvalue':m,'min':float(np.nanmin(a)),'max':float(np.nanmax(a))}
 attrs={}
 for key in ('title','source','remark','history','Conventions','description'):
  al=C.c_size_t()
  if n.nc_inq_attlen(nc,-1,key.encode(),C.byref(al))==0:
   v=C.create_string_buffer(al.value+1);rc=n.nc_get_att_text(nc,-1,key.encode(),v)
   if rc==0:attrs[key]=v.value.decode(errors='replace')
 ok(n.nc_close(nc));return names,meta,attrs
file=pathlib.Path(sys.argv[3]);compact=file.suffix=='.npz';tiles={};source_arrays={}
if compact:
 tiles=np.load(file);meta=json.loads(str(tiles['source_metadata_json']));attrs=json.loads(str(tiles['source_global_attrs_json']))
 original_source_sha=str(tiles['source_original_sha256'])
 def interp_group(g):
  ll=tiles[g+'_lon'];aa=tiles[g+'_lat'];zz=tiles[g+'_z_halfm'].astype(float)*.5
  return RegularGridInterpolator((aa,ll),zz,bounds_error=True)
else:
 grid,meta,attrs=readgrid(file);lo,la,z=grid['lon'],grid['lat'],grid['z']
 assert z.shape==(len(la),len(lo)) and np.all(np.isfinite(z))
 if lo[0]>=0:lo=(lo+180)%360-180;ix=np.argsort(lo);lo=lo[ix];z=z[:,ix]
 if la[0]>la[-1]:la=la[::-1];z=z[::-1]
 lo,idx=np.unique(lo,return_index=True);z=z[:,idx]
 original_source_sha=sha(file)
 interp=RegularGridInterpolator((la,lo),z,bounds_error=False,fill_value=None)
 def interp_group(g):return interp

D=np.fromfile(sys.argv[4],dtype=np.int16).reshape(H,W)
assert hsh(D)=='c190ef4dce6cdb4a780e3579ec3ee37e60656226a87c62f5df72ffd5205463ff'
top=np.load(S/'combined-land-topology.npz');land=top['landmask'];ocean=top['largest_ocean_4near'];assert land.sum()==1664541
own=np.load(S/'territorial-allocation-W108.npz')['territorial_index_candidate']
refs=json.load(open(sys.argv[5]))['sites'];freeze=json.load(open(BASE/'geometry-freeze.json'))
sites=[r for r in refs if r['group'] in freeze['fixed_groups']];assert len(sites)==36 and len({r['native_cell_id'] for r in sites})==36
hub=json.load(open(sys.argv[6]));hids=np.array([r['cell_id'] for r in hub]);assert len(hids)==397
Lpatch=np.load(S/'L-from-C-height-patch.npz')['cell_id'];Dpatch=np.load(sys.argv[7])['cell_id']
def idsxyz(ids):
 r,c=np.divmod(np.array(ids),W);return xyz((c+.5)*360/W-180,np.degrees(np.arcsin(1-2*(r+.5)/H)))
hubtree=cKDTree(idsxyz(hids));ptree=cKDTree(idsxyz(np.unique(np.r_[Lpatch,Dpatch])))
def disttree(tree,q):return 2*R*np.arcsin(np.minimum(1,tree.query(q)[0]/2))
# geometry only fixed point fields, no climate arrays read.
cids=np.flatnonzero(land.ravel());rr,cc=np.divmod(cids,W)
q=idsxyz(cids);weight=np.zeros(len(cids));targs=np.zeros(len(cids));tag=np.zeros(len(cids),np.int8);source=np.full(len(cids),np.nan)
protect=np.zeros(len(cids))
for g in freeze['protected_groups']:
 pts=idsxyz([s['native_cell_id'] for s in sites if s['group']==g])
 d=disttree(cKDTree(pts),q);protect=np.maximum(protect,ramp(d,12,20))
hubd=disttree(hubtree,q);patchd=disttree(ptree,q)
guard=(1-ramp(hubd,5,15))*(1-ramp(patchd,2,8))*(1-protect)
def sourcewarp(r,c,au):
 x=(c+.5)/W*2-1;y=1-2*(r+.5)/H
 if au:x+=2*475/W;y+=2*32/H
 x=(x+1)%2-1
 sx=(x+.035*np.sin(np.pi*y*1.4)+.035*np.cos(np.pi*x-y*2)*(1-y*y)+.009*np.sin(3*np.pi*x+y*2)*(1-y*y)+1)%2-1
 sy=y+(1-y*y)*(.038*np.sin(np.pi*x+y*1.5)-.025*np.cos(2*np.pi*x-y*2)+.008*np.sin(3*np.pi*x+y*2))
 return np.degrees(np.arcsin(np.clip(sy,-1,1))),sx*180
for gi,g in enumerate(freeze['target_groups'],1):
 pts=idsxyz([s['native_cell_id'] for s in sites if s['group']==g]);d=disttree(cKDTree(pts),q);w=ramp(d,15,45)
 ix=np.flatnonzero(w>0);ey,ex=sourcewarp(rr[ix],cc[ix],g=='AUSTRALIA');native=np.asarray(interp_group(g)(np.column_stack([ey,ex])))
 if not compact:
  # preserve exact source cells needed by each patch and all fixed point locations
  gst=[s for s in sites if s['group']==g];gx,gy=np.array([s['earth_lon_lat'] for s in gst]).T
  l0=max(0,np.searchsorted(lo,min(ex.min(),gx.min()))-2);l1=min(len(lo),np.searchsorted(lo,max(ex.max(),gx.max()))+2)
  a0=max(0,np.searchsorted(la,min(ey.min(),gy.min()))-2);a1=min(len(la),np.searchsorted(la,max(ey.max(),gy.max()))+2)
  source_arrays[g+'_lon']=lo[l0:l1];source_arrays[g+'_lat']=la[a0:a1];source_arrays[g+'_z_halfm']=np.rint(z[a0:a1,l0:l1]*2).astype(np.int16)
 # actual source positive only, taper water-transition heights 0..150m; coast masked already. negative real dry land not reconstructed.
 w=w[ix]*guard[ix]*np.clip(native/150,0,1)
 take=w>weight[ix];ii=ix[take];weight[ii]=w[take];targs[ii]=native[take];source[ii]=native[take];tag[ii]=gi
E=D.copy();d0=D.ravel()[cids].astype(float);e=np.rint(d0+weight*(targs-d0)).clip(1,8500).astype(np.int16);E.ravel()[cids]=e
# exact old protected intended cells, never change any unweighted or water
assert np.array_equal(E.ravel()[hids],D.ravel()[hids]);assert np.array_equal(E.ravel()[Dpatch],D.ravel()[Dpatch]);assert np.array_equal(E.ravel()[Lpatch],D.ravel()[Lpatch]);assert np.array_equal(E[~land],D[~land]);assert np.array_equal(E.ravel()[cids[weight==0]],D.ravel()[cids[weight==0]])
changed=np.flatnonzero(E.ravel()!=D.ravel()).astype(np.int32);assert len(changed)>0
np.savez_compressed(P/'E-from-D-height-patch.npz',cell_id=changed,height_m=E.ravel()[changed])
E.tofile(WORK/'E-height_m.bin')
# combined C -> E from D-from-C and E-from-D, positive all
dp=np.load(sys.argv[8]);allids=np.unique(np.r_[dp['cell_id'],changed]).astype(np.int32);np.savez_compressed(P/'E-from-C-height-patch.npz',cell_id=allids,height_m=E.ravel()[allids])
L=land.reshape(300,5,600,5).mean((1,3));dc=np.where(land,D,0).reshape(300,5,600,5).sum((1,3))/np.maximum(L*25,1);ec=np.where(land,E,0).reshape(300,5,600,5).sum((1,3))/np.maximum(L*25,1)
delta=ec-dc;cp=np.flatnonzero(delta).astype(np.int32);np.savez_compressed(P/'coarse-height-delta.npz',cell_id=cp,D_height_m=dc.ravel()[cp],E_height_m=ec.ravel()[cp],land_fraction=L.ravel()[cp])
# source samples at fixed W114 site source coord (exact original motif independent of native grid center)
if not compact:
 for g in freeze['protected_groups']:
  gst=[s for s in sites if s['group']==g];gx,gy=np.array([s['earth_lon_lat'] for s in gst]).T;rrr,ccc=np.divmod(np.array([s['native_cell_id'] for s in gst]),W);ey,ex=sourcewarp(rrr,ccc,False)
  l0=max(0,np.searchsorted(lo,min(ex.min(),gx.min()))-2);l1=min(len(lo),np.searchsorted(lo,max(ex.max(),gx.max()))+2);a0=max(0,np.searchsorted(la,min(ey.min(),gy.min()))-2);a1=min(len(la),np.searchsorted(la,max(ey.max(),gy.max()))+2)
  source_arrays[g+'_lon']=lo[l0:l1];source_arrays[g+'_lat']=la[a0:a1];source_arrays[g+'_z_halfm']=np.rint(z[a0:a1,l0:l1]*2).astype(np.int16)
 np.savez_compressed(P/'source-relief-crops.npz',**source_arrays,source_metadata_json=json.dumps(meta),source_global_attrs_json=json.dumps(attrs),source_original_sha256=original_source_sha)
rows=[]
for s in sites:
 i=int(s['native_cell_id']);r,c=divmod(i,W); x,y=s['earth_lon_lat'];v=float(interp_group(s['group'])([[y,x]])[0]);ey,ex=sourcewarp(np.array([r]),np.array([c]),s['group']=='AUSTRALIA');wsrc=float(interp_group(s['group'])(np.column_stack([ey,ex]))[0]); 
 siteidx=np.searchsorted(cids,i);landvalid=land.ravel()[i]
 rows.append({k:s[k] for k in ['id','group','role','earth_lon_lat','livs_lon_lat','native_cell_id','coarse_cell_id','D_native_land','D_coastline_distance_km','coarse_land_fraction','Earth_MERRA2_grid_elevation_m','point_usable']}|{'Earth_GMT_relief_m':v,'warped_native_center_relief_m':wsrc,'D_height_m':int(D.ravel()[i]) if landvalid else None,'E_height_m':int(E.ravel()[i]) if landvalid else None,'terrain_blend_weight':float(weight[siteidx]) if landvalid else None})
# diagnostic grade on edges touching a change. exact spherical horizontal distance
mask=np.zeros(H*W,bool);mask[changed]=1;mask=mask.reshape(H,W)
edges=[]
for dr,dc0 in [(1,0),(0,1)]:
 r1,c1=np.nonzero(mask|np.roll(mask,(-dr,-dc0),(0,1)));r2=r1+dr;c2=(c1+dc0)%W;ok=(r2<H)
 r1,c1,r2,c2=r1[ok],c1[ok],r2[ok],c2[ok]
 ok=land[r1,c1]&land[r2,c2];r1,c1,r2,c2=r1[ok],c1[ok],r2[ok],c2[ok]
 dkm=distance(idsxyz(r1*W+c1),idsxyz(r2*W+c2))
 db=np.abs(D[r1,c1].astype(float)-D[r2,c2])/np.maximum(dkm*1000,1)*100
 eb=np.abs(E[r1,c1].astype(float)-E[r2,c2])/np.maximum(dkm*1000,1)*100
 edges.append(np.column_stack([db,eb]))
a=np.concatenate(edges);stats={k:dict(p95=float(np.percentile(v,95)),p99=float(np.percentile(v,99)),maximum=float(v.max())) for k,v in zip(['D_percent','E_percent'],a.T)}
res={'status':'E terrain candidate only; no climate or water validation','D_native_sha256':hsh(D),'E_native_sha256':hsh(E),'land_sha256':hsh(land),'ocean_sha256':hsh(ocean),'territory_sha256':hsh(own),'source_grid':str(file.name),'source_grid_sha256':original_source_sha,'source_input_sha256':sha(file),'source_metadata':meta,'source_global_attrs':attrs,'E_from_D_sha256':sha(P/'E-from-D-height-patch.npz'),'E_from_C_sha256':sha(P/'E-from-C-height-patch.npz'),'changed_native_cells':len(changed),'changed_coarse_cells':len(cp),'changed_area_km2':len(changed)*4*np.pi*R*R/(H*W),'height_delta_m':{'min':int((E.ravel()[changed].astype(int)-D.ravel()[changed]).min()),'max':int((E.ravel()[changed].astype(int)-D.ravel()[changed]).max())},'hubs_fixed':len(hids),'D_corrections_fixed':len(Dpatch),'L_corrections_fixed':len(Lpatch),'water_fixed':True,'slope_touching_changed_edges':stats,'sites':rows,'groups_changed':{g:int(np.sum((tag==gi)&(e!=d0))) for gi,g in enumerate(freeze['target_groups'],1)}}
(P/'terrain-review.json').write_text(json.dumps(res,indent=2)+"\n")
print({k:v for k,v in res.items() if k!='sites'})
