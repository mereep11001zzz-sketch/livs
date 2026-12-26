"""Conservative Hstrict connected local centre alternatives for the 10 material W121 cases."""
import numpy as np,sys,json,pathlib,hashlib
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.ndimage import maximum_filter,minimum_filter
s=pathlib.Path(sys.argv[1]);pfile=pathlib.Path(sys.argv[2]);zf=pathlib.Path(sys.argv[3]);sites=pathlib.Path(sys.argv[4]);out=pathlib.Path(sys.argv[5]);z=np.fromfile(zf,'<i2');L=np.load(s/'combined-land-topology.npz')['landmask'].ravel();T=np.load(s/'territorial-allocation-candidate.npz')['territorial_index_candidate'].ravel();C=np.load(s/'catchment-maps.npz')['new_hub_index'].ravel()
P=np.load(pfile)['urban_population'].ravel().astype(np.int64);h={x['hub_id']:x for x in json.load(open(s/'hubs.json'))};target={x['hub_id']:x['site_cell_id'] for x in json.load(open(sites))}
def km(a,b):
 a=np.asarray(a);b=np.asarray(b);r,c=np.divmod(a,3000);rr,cc=np.divmod(b,3000);lat=np.arcsin(1-2*(r+.5)/1500);lt=np.arcsin(1-2*(rr+.5)/1500)
 return 2500*np.arcsin(np.clip(np.sqrt(np.sin((lt-lat)/2)**2+np.cos(lat)*np.cos(lt)*np.sin((cc-c)*np.pi/3000)**2),0,1))
def exp(turn):
 p=[int(turn[0])]
 for a,b in zip(turn,turn[1:]):
  r,c=divmod(a,3000);rr,cc=divmod(b,3000)
  if c==cc:
   st=3000 if b>a else -3000;p.extend(range(a+st,b+st,st))
  else:
   d=(cc-c+1500)%3000-1500;st=1 if d>0 else -1;p.extend(r*3000+(c+i*st)%3000 for i in range(1,abs(d)+1))
 return p
roadnodes=np.unique(np.concatenate([exp(e['path_turn_cells']) for e in json.load(open(s/'road-corridors.json'))]));r,c=np.divmod(roadnodes,3000);lat=np.arcsin(1-2*(r+.5)/1500);lon=np.deg2rad((c+.5)*.12-180);xyz=np.c_[np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)]
from scipy.spatial import cKDTree
tree=cKDTree(xyz)
def nearest_road(a):
 r,c=np.divmod(a,3000);lat=np.arcsin(1-2*(r+.5)/1500);lon=np.deg2rad((c+.5)*.12-180)
 xyz=np.c_[np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)];d,i=tree.query(xyz);return km(a,roadnodes[i])
zz=z.reshape(1500,3000);ll=L.reshape(1500,3000);relief=(maximum_filter(np.where(ll,zz,-32768),size=5,mode=('nearest','wrap')).astype(np.int32)-minimum_filter(np.where(ll,zz,32767),size=5,mode=('nearest','wrap')).astype(np.int32)).ravel()
res=[]
for hid,cand in target.items():
 old=h[hid]['cell_id'];y,x=divmod(old,3000);r0=max(0,y-30);r1=min(1500,y+31);pole=max(abs(np.arcsin(1-2*(r0+.5)/1500)),abs(np.arcsin(1-2*(r1-.5)/1500)))
 half=min(1499,int(np.ceil(40/(2.618*np.cos(pole))))+4);cols=np.arange(x-half,x+half+1)%3000;H=r1-r0;W=len(cols);ids=np.arange(H*W).reshape(H,W);glob=(np.arange(r0,r1)[:,None]*3000+cols[None,:]).ravel();lookup={int(v):i for i,v in enumerate(glob)};rad=km(old,glob)
 # Same assigned catchment strictly, not allow unknown cell. Conservative test distinct from primary access.
 allowed=L[glob]&(T[glob]==T[old])&(C[glob]==h[hid]['map_index'])&(rad<=40+1e-9)
 m=allowed.reshape(H,W);w=np.where(allowed,P[glob],0);a=m[:,:-1]&m[:,1:];b=m[:-1,:]&m[1:,:];u=np.r_[ids[:,:-1][a],ids[:-1,:][b]];v=np.r_[ids[:,1:][a],ids[1:,:][b]];dist=km(glob[u],glob[v]);grade=abs(z[glob[u]].astype(float)-z[glob[v]])/(10*dist)
 ok=grade<=6;u,v,d=u[ok],v[ok],dist[ok];mat=coo_matrix((np.r_[d,d],(np.r_[u,v],np.r_[v,u])),shape=(len(glob),len(glob))).tocsr()
 ss=lookup[old];ds,pr=dijkstra(mat,indices=ss,return_predecessors=True);baseline=(ds<=20+1e-9);hp=int(w[baseline].sum())
 a0=allowed&(P[glob]>0)&(glob!=old)&np.isfinite(ds)&(ds<=40+1e-9);a1=a0&(rad>=2-1e-9);a2=a1&(relief[glob]<=300);eligible=np.flatnonzero(a2)
 if len(eligible):eligible=eligible[nearest_road(glob[eligible])<=10+1e-9]
 q={'hub_id':hid,'historical_cell_id':old,'W121_selected_service_cell_id':cand,'W121_service_same_catchment_6pct_access_distance_km':float(ds[lookup[cand]]) if np.isfinite(ds[lookup[cand]]) else None,'screen_counts':{'other_occupied_same_assignment_land_reachable_6pct':int(a0.sum()),'also_distance_at_least2km':int(a1.sum()),'also_relief_le300m':int(a2.sum()),'also_old_road_node_within10km':len(eligible)},'eligible_connected_alternative_count':len(eligible),'historic_20km6_urban':hp,'best_connected_alternative':None}
 best=None
 for i in range(0,len(eligible),64):
  e=eligible[i:i+64];dmat=dijkstra(mat,indices=e)
  for j,d in zip(e,dmat):
   covered=(d<=20+1e-9);gain=int(w[covered&~baseline].sum());total=int(w[covered|baseline].sum());sp=int(w[covered].sum());val=(-gain,-sp,float(ds[j]),int(glob[j]),int(j))
   if best is None or val<best:best=val
 if best:
  gain,sp,d,c,j=best;path=[j]
  while path[-1]!=ss:path.append(int(pr[path[-1]]));assert path[-1]>=0
  path=glob[path[::-1]];dis=km(path[:-1],path[1:]);g=abs(np.diff(z[path].astype(float)))/(10*dis)
  assert path[0]==old and path[-1]==c and g.max(initial=0)<=6+1e-9 and L[path].all() and (C[path]==h[hid]['map_index']).all()
  q['best_connected_alternative']={'candidate_cell_id':c,'height_m':int(z[c]),'existing_urban_population_at_cell':int(P[c]),'5x5_relief_m':int(relief[c]),'distance_to_old_road_node_km':float(nearest_road(np.array([c]))[0]),'service_only_20km6_urban':-sp,'dual_20km6_urban':hp-gain,'additional_urban_20km6_vs_historic':-gain,'historic_to_site_path_cells':path.tolist(),'historic_to_site_ground_distance_km':float(dis.sum()),'max_ground_grade_pct':float(g.max(initial=0)),'no_population_reassignment':True}
 res.append(q);print(hid,len(eligible),None if not q['best_connected_alternative'] else (q['best_connected_alternative']['additional_urban_20km6_vs_historic'],round(q['best_connected_alternative']['historic_to_site_ground_distance_km'],2)),flush=True)
out.write_text(json.dumps({'status':'Hstrict conservative local access alternatives, not adopted','candidate_source_sha256':hashlib.sha256(sites.read_bytes()).hexdigest(),'height_sha256':hashlib.sha256(zf.read_bytes()).hexdigest(),'strict_assigned_catchment_only':True,'screen':'40km historical radius; positive assigned urban, not old point, distance≥2km, 5x5 relief≤300m, old road node proximity≤10km, actual 6% four-neighbor historic connection within40km, maximize extra 20km6 urban union without moving populations. Road-node proximity not built connection.','rows':res},indent=2))
