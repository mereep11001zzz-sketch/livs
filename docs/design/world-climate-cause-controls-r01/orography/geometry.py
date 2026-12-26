#!/usr/bin/env python3
"""Reference-frame transects predeclared from geography only; no rainfall-based selection or correction."""
import numpy as np,json,sys,hashlib
from pathlib import Path
from scipy.spatial import cKDTree
S=Path(sys.argv[1]);O=Path(sys.argv[2]);O.mkdir(exist_ok=True,parents=True)
H,W=1500,3000;CH,CW=300,600;R=1250
z=np.load(S/'elevation-candidate.npz')['height_m'].copy()
p=np.load(S/'island-patch.npz');a,b,c,d=p['crop'];z[a:b,c:d]=p['height_m']
p=np.load(S/'terrain-C-patch.npz');z[p['rows'],p['cols']]=p['height_m']
p=np.load(S/'L-from-C-height-patch.npz');z.ravel()[p['cell_id']]=p['height_m']
t=np.load(S/'combined-land-topology.npz');L=t['landmask'];Ocean=t['largest_ocean_4near'];assert (z[L]>0).all() and (z[Ocean]<0).all()
j=json.load(open(S/'L-review.json'));assert hashlib.sha256(z.tobytes()).hexdigest()==j['native_height_sha256']
# R03 coordinate warp exact formula same as W107; use inverse via spherical nearest source grid.
# Limit search to large region 30–72E, 0–40N covering these lines and full uncertainty.
rr,cc=np.mgrid[240:750,1700:2120];xn=cc/W*2-1;yn=1-2*rr/H
xsrc=(xn+.035*np.sin(np.pi*yn*1.4)+.035*np.cos(np.pi*xn-yn*2)*(1-yn**2)+.009*np.sin(3*np.pi*xn+yn*2)*(1-yn**2)+1)%2-1
ysrc=yn+(1-yn**2)*(.038*np.sin(np.pi*xn+yn*1.5)-.025*np.cos(2*np.pi*xn-yn*2)+.008*np.sin(3*np.pi*xn+yn*2))
sx=np.rint((xsrc+1)*W/2).astype(int)%W;sy=np.clip(np.rint((1-ysrc)*H/2).astype(int),0,H-1)
def lonlat(y,x):return (x+.5)*360/W-180,np.degrees(np.arcsin(1-2*(y+.5)/H))
def xyz(lo,la):
 lo,la=np.broadcast_arrays(np.radians(lo),np.radians(la));return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
def arc(d):return 2*R*np.arcsin(np.clip(d/2,0,1))
slo,sla=lonlat(sy,sx);q=xyz(slo,sla).reshape(-1,3);kd=cKDTree(q)
# native sea center distance (not a distance to exact subgrid coastline) in wide study window;
# east/west slope sign and height use geodesic grid spacing, no external DEM.
my,mx=np.where(Ocean[200:820,1600:2250]);my+=200;mx+=1600
ocean_tree=cKDTree(xyz(*lonlat(my,mx)))
dy=np.abs(np.diff(np.arcsin(1-2*(np.arange(H)+.5)/H)))*R
coarseL=L.reshape(CH,5,CW,5).mean((1,3));h=np.where(L,z,0).reshape(CH,5,CW,5).mean((1,3))/np.maximum(coarseL,1e-12)
# Predeclared endpoints, from real geography motifs only: Dhofar S/N (near Salalah), Hajar N/interior
lines={'Dhofar':[54.1,16.4,54.1,19.5],'Hajar':[57.7,24.7,56.8,21.9]}
result={'status':'LIVS R03 warped reference transects, geography only, no claim of measured Oman or exact mountain map','source_lines_earth_reference_lon_lat':lines,'native_height_sha256':hashlib.sha256(z.tobytes()).hexdigest(),'reference_inverse_search_native_rows_cols':[240,750,1700,2120],'groups':{}}
for name,(lo,la,lob,lab) in lines.items():
 v=np.linspace([lo,la],[lob,lab],81);dist,idx=kd.query(xyz(v[:,0],v[:,1]),workers=1)
 y=rr.ravel()[idx];x=cc.ravel()[idx];ids=y*W+x
 # Deduplicate consecutive repeats on native grid, no geography or weather selection.
 take=np.r_[True,ids[1:]!=ids[:-1]];y=y[take];x=x[take];v=v[take];dist=dist[take]
 g=xyz(*lonlat(y,x));cum=np.r_[0,np.cumsum(arc(np.linalg.norm(np.diff(g,axis=0),axis=1)))]
 coast=arc(ocean_tree.query(g,workers=1)[0]);lo2,la2=lonlat(y,x);he=z[y,x];le=L[y,x];oc=Ocean[y,x]
 Rw=[]
 for k in range(len(y)):
  ii,jj=int(y[k]),int(x[k]);center=int(he[k]);nbs=[]
  for ddy,ddx in [(0,1),(0,-1),(1,0),(-1,0)]:
   yi,xi=ii+ddy,(jj+ddx)%W
   if 0<=yi<H and L[ii,jj] and L[yi,xi]:
    dd=float(arc(np.linalg.norm(xyz(*lonlat(ii,jj))-xyz(*lonlat(yi,xi)))))
    nbs.append(abs(int(z[yi,xi])-center)/dd/10)
  Rw.append({'native_cell_id':ii*W+jj,'native_row':ii,'native_col':jj,'coarse_row':ii//5,'coarse_col':jj//5,'earth_target_lon_lat_deg':v[k].tolist(),'LIVS_lon_lat_deg':[float(lo2[k]),float(la2[k])],'inverse_source_error_km_at_LIVS_radius':float(arc(dist[k])),'distance_along_km':float(cum[k]),'height_m':center if le[k] or oc[k] else None,'medium':'land' if le[k] else 'ocean' if oc[k] else 'inland_water','ocean_center_distance_km':float(coast[k]),'adjacent_native_land_grade_max_pct':max(nbs) if nbs else None,'climate_block_land_fraction':float(coarseL[ii//5,jj//5]),'climate_block_mean_land_height_m':float(h[ii//5,jj//5])})
 result['groups'][name]={'n_native_points':len(Rw),'n_land_points':int(le.sum()),'n_ocean_points':int(oc.sum()),'max_land_height_m':int(he[le].max()) if le.any() else None,'coarse_distinct_cells':len(set((p['coarse_row'],p['coarse_col']) for p in Rw)),'samples':Rw}
(O/'transect-geometry.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print({k:{kk:vv for kk,vv in g.items() if kk!='samples'} for k,g in result['groups'].items()})
