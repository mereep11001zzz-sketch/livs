"""Endpoint altitude/apron geometry diagnostic; no changes written to terrain or hub IDs."""
import json,pathlib,sys,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
p=pathlib.Path(sys.argv[1]);base=pathlib.Path(sys.argv[2]);zpath=pathlib.Path(sys.argv[3]);z=np.fromfile(zpath,'<i2');L=np.fromfile(base/'terrain-base/D-land.bin','u1').astype(bool);T=np.load(p.parent/'inputs/territorial-allocation-candidate.npz')['territorial_index_candidate'].ravel()
def km(x,y):
 x=np.asarray(x);y=np.asarray(y);r,c=np.divmod(x,3000);rr,cc=np.divmod(y,3000);lat=np.arcsin(1-2*(r+.5)/1500);lt=np.arcsin(1-2*(rr+.5)/1500)
 return 2500*np.arcsin(np.clip(np.sqrt(np.sin((lt-lat)/2)**2+np.cos(lat)*np.cos(lt)*np.sin((cc-c)*np.pi/3000)**2),0,1))
epdata={}
for r in json.load(open(p/'endpoint-structural-limits.json'))['rows']:
 for x in r['endpoint_local_exits']:
  if x['allowed_grade12_neighbors']==0:
   hid=next(q for q in json.load(open(base/'routes-source/hubs.json')) if q['cell_id']==x['cell_id'])['hub_id'];epdata[x['cell_id']]={'hub_id':hid,**x}
results=[]
for c,x in epdata.items():
 # Minimum absolute hypothetical hub elevation change for any allowed native neighboring cell.
 rec={'hub_id':x['hub_id'],'cell_id':c,'unchanged_height_m':int(z[c]),'approach':[],'adjacent_terrain':x['land_neighbors'],'altitude_sensitivity':[]}
 own=T[c];n=[v['neighbor_cell'] for v in x['land_neighbors'] if T[v['neighbor_cell']]==own]
 assert n
 for G in [6,12]:
  for B in [0,200]:
   best=None
   for q in n:
    cap=10*G*float(km(c,q))+B;lo=int(z[q])-cap;hi=int(z[q])+cap;new=float(np.clip(int(z[c]),lo,hi));delta=new-int(z[c]);a=(abs(delta),q,delta,new,lo,hi)
    if best is None or a<best:best=a
   _,q,delta,new,lo,hi=best
   rec['altitude_sensitivity'].append({'grade_limit_pct':G,'neighbor_profile_offset_bound_m':B,'same_owner_neighbor':q,'min_hypothetical_hub_height_delta_m':delta,'hypothetical_hub_height_m':new,'one_edge_height_interval_m':[lo,hi],'not_applied':True})
 # Shortest unmodified-native geometry to all cells in same ownership, 60 cell crop. 
 # Find nearest candidate with natural endpoint elevation reachable by a linear vertical profile,
 # holding existing hub altitude but allowing arbitrary intermediate support modification.
 y,x0=divmod(c,3000);r0=max(0,y-60);r1=min(1500,y+61);c0=max(0,x0-60);c1=min(3000,x0+61);w=c1-c0;h=r1-r0
 ids=np.arange(h*w).reshape(h,w);glob=(np.arange(r0,r1)[:,None]*3000+np.arange(c0,c1)[None,:]).ravel();mask=(L[glob]&(T[glob]==own)).reshape(h,w)
 v1=mask[:,:-1]&mask[:,1:];v2=mask[:-1,:]&mask[1:,:];u=np.r_[ids[:,:-1][v1],ids[:-1,:][v2]];v=np.r_[ids[:,1:][v1],ids[1:,:][v2]];d=km(glob[u],glob[v]);mat=coo_matrix((np.r_[d,d],(np.r_[u,v],np.r_[v,u])),shape=(len(glob),len(glob))).tocsr()
 start=(y-r0)*w+x0-c0;dd,pr=dijkstra(mat,indices=start,return_predecessors=True)
 for G in [6,12]:
  keep=np.flatnonzero((dd>0)&np.isfinite(dd)&(abs(z[glob].astype(float)-int(z[c]))<=10*G*dd))
  if not len(keep):rec['approach'].append({'grade_limit_pct':G,'status':'no native terrain rejoin on local minimum-distance land paths'});continue
  end=keep[np.argmin(dd[keep])];path=[int(end)]
  while path[-1]!=start:path.append(int(pr[path[-1]]));assert path[-1]>=0
  path=glob[path[::-1]];d=km(path[:-1],path[1:]);xval=np.r_[0,np.cumsum(d)];h0=int(z[path[0]]);h1=int(z[path[-1]]);profile=h0+(h1-h0)*xval/xval[-1];off=profile-z[path];grade=abs(np.diff(profile))/(10*d)
  assert grade.max(initial=0)<=G+1e-8
  radius=float(km(path,c).max())
  rec['approach'].append({'grade_limit_pct':G,'status':'mathematical straight grade interpolation to native rejoin, arbitrary intermediate elevation deviation not built','native_landing_cell':int(path[-1]),'native_landing_height_m':h1,'travel_distance_km':float(xval[-1]),'max_geodesic_radius_km_along_path':radius,'cell_count':len(path),'path_cells':path.tolist(),'distance_along_km':xval.tolist(),'native_height_m':z[path].astype(int).tolist(),'linear_profile_height_m':profile.tolist(),'max_absolute_terrain_deviation_m':float(abs(off).max()),'max_positive_offset_m':float(max(0,off.max())),'max_negative_offset_m':float(max(0,(-off).max())),'grade_pct':float(grade.max(initial=0))})
 results.append(rec)
(p/'endpoint-apron-diagnostics.json').write_text(json.dumps({'scope':'Same-owner four-neighbor endpoint altitude sensitivity, and shortest native corridor path whose terrain endpoint can be joined by a constant-grade mathematical deck. Minimum distance only among shortest candidate paths. No terrain or real facility changed; arbitrary intermediate cut/fill is a diagnostic of the problem, not apron feasibility.','rows':results},indent=2))
for r in results:
 print(r['hub_id'],r['unchanged_height_m'])
 for a in r['altitude_sensitivity']:print('  ',a['grade_limit_pct'],a['neighbor_profile_offset_bound_m'],round(a['min_hypothetical_hub_height_delta_m'],2),round(a['hypothetical_hub_height_m'],2))
 for a in r['approach']:print('  rejoin',a['grade_limit_pct'],a.get('travel_distance_km'),a.get('max_geodesic_radius_km_along_path'),a.get('max_absolute_terrain_deviation_m'))
