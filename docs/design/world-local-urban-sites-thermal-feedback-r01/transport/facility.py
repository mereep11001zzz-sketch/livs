#!/usr/bin/env python3
"""WORLD121 coarse site/facility comparison, no physical construction.
python facility.py INPUT_DIR HEIGHT_BIN OUT_JSON [SITE_LEDGER_JSON]
SITE_LEDGER JSON mapping hub_id -> candidate cell or rows [{hub_id,site_cell_id}]
"""
import pathlib,sys,json,numpy as np,hashlib
from scipy.ndimage import maximum_filter,minimum_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from collections import defaultdict,Counter
s=pathlib.Path(sys.argv[1]);zp=pathlib.Path(sys.argv[2]);out=pathlib.Path(sys.argv[3]);H=1500;W=3000;N=H*W
def read(n):return json.load(open(s/n))
z=np.fromfile(zp,'<i2');assert len(z)==N
p=np.load(s/'combined-land-topology.npz');L=p['landmask'].ravel();O=p['largest_ocean_4near'].ravel();assert L.sum()==1664541 and not (L&O).any()
T=np.load(s/'territorial-allocation-candidate.npz')['territorial_index_candidate'].ravel()
catch=np.load(s/'catchment-maps.npz');U=catch['new_hub_index'].ravel()
hubs={x['hub_id']:x for x in read('hubs.json')};terms={x['hub_id']:x for x in read('transport-terminals.json')};assert len(hubs)==397 and len(terms)==356
assert all(L[x['cell_id']] for x in hubs.values()) and all(t['cell']==hubs[k]['cell_id'] for k,t in terms.items())
sites={};sitepath=None
if len(sys.argv)>4:
 sitepath=pathlib.Path(sys.argv[4]);j=json.load(open(sitepath));rows=j.get('rows',j) if isinstance(j,dict) else j
 if isinstance(rows,list):sites={r['hub_id']:int(r['site_cell_id']) for r in rows if r.get('site_cell_id') is not None}
 elif isinstance(rows,dict):sites={k:int(v) for k,v in rows.items() if isinstance(v,(int,float))}
 else:raise ValueError('site ledger schema')
 def chk(h,c):
  a=hubs[h]['cell_id'];assert L[c] and T[c]==T[a] and U[c] in (0,hubs[h]['map_index'])
 for h,c in sites.items():assert h in hubs;chk(h,c)
def km(a,b):
 a=np.asarray(a);b=np.asarray(b);r,c=np.divmod(a,W);rr,cc=np.divmod(b,W);la=np.arcsin(1-2*(r+.5)/H);lt=np.arcsin(1-2*(rr+.5)/H)
 return 2500*np.arcsin(np.clip(np.sqrt(np.sin((lt-la)/2)**2+np.cos(la)*np.cos(lt)*np.sin((cc-c)*np.pi/W)**2),0,1))
def nbr(c):
 r,x=divmod(int(c),W);return [y*W+k%W for y,k in ((r-1,x),(r+1,x),(r,x-1),(r,x+1)) if 0<=y<H]
# Explicit global land relief and owner 3x3 tests. Boundary longitude wrap, polar rows nearest.
land=L.reshape(H,W);height=z.reshape(H,W);owner=T.reshape(H,W)
mx=maximum_filter(np.where(land,height,-32768),size=3,mode=('nearest','wrap'))
mn=minimum_filter(np.where(land,height,32767),size=3,mode=('nearest','wrap'))
relief=(mx.astype(np.int32)-mn.astype(np.int32)).ravel()
allland=minimum_filter(land,size=3,mode=('nearest','wrap')).ravel()
sameowner=(maximum_filter(owner,size=3,mode=('nearest','wrap'))==minimum_filter(owner,size=3,mode=('nearest','wrap'))).ravel()
airport_legacy=L&(z>0)&(z<3000)&(relief<=150)
airport_150=airport_legacy&allland&sameowner
airport_50=airport_150&(relief<=50)
station_50=L&allland&sameowner&(relief<=50)
coast=np.zeros(N,bool);oc=O.reshape(H,W)
co=(np.roll(oc,1,1)|np.roll(oc,-1,1)|np.r_[oc[1:],np.zeros((1,W),bool)]|np.r_[np.zeros((1,W),bool),oc[:-1]])
coast=(L.reshape(H,W)&co).ravel()
water_margin=(minimum_filter(oc,size=3,mode=('nearest','wrap'))).ravel()
railrefs=read('rail-corridor-candidates.json');rail_hubs={h for x in railrefs for h in (x['from_hub'],x['to_hub'])}
roads=read('road-corridors.json');road_hubs={h for x in roads for h in (x['from_hub'],x['to_hub'])}
sea=read('sea-corridors.json')
def exp(turn):
 a=[int(turn[0])]
 for x,y in zip(turn,turn[1:]):
  r,c=divmod(x,W);rr,cc=divmod(y,W)
  if c==cc:
   st=W if y>x else -W;a.extend(range(x+st,y+st,st))
  elif r==rr:
   d=(cc-c+W//2)%W-W//2;st=1 if d>0 else -1;a.extend(r*W+(c+i*st)%W for i in range(1,abs(d)+1))
  else: raise ValueError((x,y))
 return a
rail_link={r['id']:exp(r['path_turn_cells']) for r in roads}
railpaths=defaultdict(set)
for e in railrefs:
 p=rail_link[e['road_corridor_reference']];railpaths[e['from_hub']].update(p);railpaths[e['to_hub']].update(p)
# Facility location candidates are not automatically new city centers. Retain W85 IDs as site records with candidate geometry.
def search(h,origin,maxkm=40):
 old=h['cell_id'];r,c=divmod(old,W);ro,co=divmod(origin,W)
 # bounding row/col based on conservative 40km native points; use 100-cell halfwidth at high lat.
 rr0=max(0,r-30);rr1=min(H,r+31);pole=max(abs(np.arcsin(1-2*(rr0+.5)/H)),abs(np.arcsin(1-2*(rr1-.5)/H)));half=min(1499,int(np.ceil(40/(2.618*np.cos(pole))))+4);cols=(np.arange(c-half,c+half+1)%W);hh=rr1-rr0;ww=len(cols)
 ids=np.arange(hh*ww).reshape(hh,ww);glob=(np.arange(rr0,rr1)[:,None]*W+cols[None,:]).ravel()
 locmap={int(v):i for i,v in enumerate(glob)}
 rad=km(old,glob)
 # access may traverse unassigned urban cells; never claim unknown catchment assignment.
 legal=L[glob]&(T[glob]==T[old])&((U[glob]==0)|(U[glob]==h['map_index']))&(rad<=maxkm+1e-9)
 if not legal[locmap[origin]]:return None
 m=legal.reshape(hh,ww);a=m[:,:-1]&m[:,1:];b=m[:-1,:]&m[1:,:];u=np.r_[ids[:,:-1][a],ids[:-1,:][b]];v=np.r_[ids[:,1:][a],ids[1:,:][b]]
 gu,gv=glob[u],glob[v];dist=km(gu,gv);gg=abs(z[gu].astype(float)-z[gv])/(10*dist)
 paths={}
 for th in [None,2.5,6,12]:
  keep=np.ones(len(u),bool) if th is None else gg<=th
  uu,vv,dd=u[keep],v[keep],dist[keep]
  mat=coo_matrix((np.r_[dd,dd],(np.r_[uu,vv],np.r_[vv,uu])),shape=(len(glob),len(glob))).tocsr();d,p=dijkstra(mat,indices=locmap[origin],return_predecessors=True)
  paths[th]=(d,p)
 def getpath(cell,threshold):
  if cell not in locmap:return None
  e=locmap[cell];d,p=paths[threshold]
  if not np.isfinite(d[e]):return None
  a=[e];start=locmap[origin]
  while a[-1]!=start:a.append(int(p[a[-1]]));assert a[-1]>=0
  path=glob[a[::-1]];dist=km(path[:-1],path[1:]);grade=abs(np.diff(z[path].astype(float)))/(10*dist)
  assert path[0]==origin and path[-1]==cell and L[path].all() and (T[path]==T[old]).all() and set(U[path])<={0,h['map_index']}
  return {'path_cells':path.tolist(),'distance_km':float(dist.sum()),'max_ground_grade_pct':float(grade.max(initial=0)),'unassigned_catchment_cells':int((U[path]==0).sum())}
 def candidates(mask,threshold,extent):
  d,p=paths[threshold];k=np.flatnonzero(np.isfinite(d)&legal&(rad<=extent+1e-9)&mask[glob])
  return k[np.argsort(d[k],kind='stable')]
 def best(mask,th,extent):
  a=candidates(mask,th,extent)
  if not len(a):return None
  q=int(glob[a[0]]);return {'cell_id':q,'height_m':int(z[q]),'distance_from_original_center_km':float(km(old,q)),'catchment_state':'same_assigned' if U[q]==h['map_index'] else 'unassigned_not_verified','3x3_land_relief_m':int(relief[q]),'access':getpath(q,th)}
 return glob,legal,paths,getpath,candidates,best
def portal(c):
 opts=[]
 for n in nbr(c):
  if O[n]:
   dep=int(-z[n]);assert dep>0
   # Next marine 3x3 fully-open candidate distance within local connected ocean, not real clearance.
   oo=[i for i in nbr(n) if O[i]]
   opts.append({'ocean_cell':int(n),'coarse_ocean_depth_m':dep,'marine_neighbor_count':len(oo),'near_3x3_ocean_core':bool(water_margin[n]),'shore_crossing_center_km':float(km(c,n))})
 return sorted(opts,key=lambda x:(-x['marine_neighbor_count'],-int(x['near_3x3_ocean_core']),x['shore_crossing_center_km'],x['ocean_cell']))
def facility(h,origin):
 q=search(h,origin);old=h['cell_id'];hid=h['hub_id'];t=terms.get(hid,{});r={'hub_id':hid,'historic_cell_id':old,'service_site_candidate_cell':origin,'service_site_height_m':int(z[origin]),'historic_height_m':int(z[old]),'urban_population_at_historic_cell_unchanged':h['urban_at_cell'],'urban_catchment_population_unchanged':h['land_connected_catchment_urban']}
 if q is None:r['search_status']='service_candidate_not_within40km_or_same_catchment_gate';return r
 glob,legal,paths,getpath,candidates,best=q
 for name,m,oldsite in [('airport',airport_150,t.get('airport_cell')),('rail_station',station_50,old if hid in rail_hubs else None),('port',coast,t.get('port_land_cell'))]:
  if oldsite is None:continue
  f={'provisional_facility_id':hid+'-'+name,'old_site_cell':int(oldsite),'old_site_height_m':int(z[oldsite]),'old_site_media_land':bool(L[oldsite]),'old_site_3x3_terrain_relief_m':int(relief[oldsite]),'old_site_same_owner':bool(T[oldsite]==T[old]),'old_site_catchment_state':'same_assigned' if U[oldsite]==h['map_index'] else 'unassigned_not_verified' if U[oldsite]==0 else 'other_assigned','old_site_geometry_screen':bool(m[oldsite]),'old_site_access':{str(th):getpath(oldsite,th) for th in [6,12]}}
  if name=='airport':f['old_legacy_relief_height_screen']=bool(airport_legacy[oldsite]);f['old_strict50_screen']=bool(airport_50[oldsite]);f['selected_old_air_terminal']=bool(t['selected_air_terminal'])
  if name=='port':
   oldoc=t['port_ocean_cell'];f['old_ocean_cell']=oldoc;f['old_portal_media_valid']=bool(L[oldsite] and O[oldoc] and oldoc in nbr(oldsite));f['old_portal_depth_candidate_m']=int(-z[oldoc]) if O[oldoc] else None;f['old_actual_ocean_neighbors']=portal(oldsite) if L[oldsite] else []
   f['selected_old_sea_terminal']=bool(t['selected_sea_terminal'])
  if name=='rail_station':f['old_identity_is_city_anchor_not_built_station']=True
  alternatives={}
  for ext in [10,20,40]:
   for th in [6,12]:
    a=best(m,th,ext)
    if a and name=='port':a['ocean_portal_candidates']=portal(a['cell_id'])
    if a and name=='rail_station':a['nearest_existing_rail_reference_cell_km']=float(np.min(km(a['cell_id'],np.array(sorted(railpaths[hid])))))
    alternatives[f'{ext}km_{th}pct']=a
  if name=='airport':
   a=best(airport_50,6,40);alternatives['40km_6pct_strict50']=a
  if name=='rail_station':
   # rail-grade link to chosen station is separate reference screening; no chosen station track built.
   a=best(station_50,2.5,40);alternatives['40km_2p5pct_access_reference']=a
  f['local_alternatives']=alternatives;r[name]=f
 # For all 397: old/new service site has candidate geometric access to nearby own urban/hub context; empty catchment cells are unknown.
 rr={}
 for ext in [10,20,40]:
  for th in [6,12]:
   d,_=paths[th];rr[f'{ext}km_{th}pct']={'reachable_other_assigned_urban_cells':int((np.isfinite(d)&legal&(km(old,glob)<=ext+1e-9)&(U[glob]==h['map_index'])&(glob!=origin)).sum())}
 r['same_assigned_urban_access']=rr
 r['historic_center_access_from_service_site']={str(th):getpath(old,th) for th in [6,12]}
 return r
rows=[]
for hid,h in hubs.items():
 origin=sites.get(hid,h['cell_id']);rows.append(facility(h,origin))
 if len(rows)%50==0:print('facilities',len(rows),flush=True)
def tally(rows):
 q={}
 for name in ['port','airport','rail_station']:
  r=[x[name] for x in rows if name in x];q[name]={'old_facility_candidate_count':len(r),'old_geometry_screen':sum(x['old_site_geometry_screen'] for x in r),'old_site_and6_access':sum(x['old_site_geometry_screen'] and x['old_site_access']['6'] is not None for x in r),'alternatives_by_range_grade':{k:sum(x['local_alternatives'].get(k) is not None for x in r) for k in sorted({k for x in r for k in x['local_alternatives']})}}
  q[name]['40km6_actual_different_site_candidates']=sum(x['local_alternatives']['40km_6pct'] is not None and x['local_alternatives']['40km_6pct']['cell_id']!=x['old_site_cell'] for x in r)
  if name=='port':
   q[name]['old_ocean_valid_pairs']=sum(x['old_portal_media_valid'] for x in r);q[name]['old_ocean_invalid_pairs']=len(r)-q[name]['old_ocean_valid_pairs'];q[name]['restoration_candidates_invalid_old_port_with_40km6']=sum(not x['old_portal_media_valid'] and x['local_alternatives']['40km_6pct'] is not None for x in r)
  if name=='airport':q[name]['old_legacy_150m_height_screen']=sum(x['old_legacy_relief_height_screen'] for x in r);q[name]['old_selected_airports']=sum(x['selected_old_air_terminal'] for x in r);q[name]['selected_40km6_alt']=sum(x['selected_old_air_terminal'] and x['local_alternatives']['40km_6pct'] is not None for x in r)
 return q
summary={'source_commit':'6f4ca5f0856b9aecc6c367f8e7c54584ddeea9a0','source_height_sha256':hashlib.sha256(z.tobytes()).hexdigest(),'site_ledger_sha256':hashlib.sha256(sitepath.read_bytes()).hexdigest() if sitepath else None,'hubs':len(hubs),'service_sites_different_from_historic_cell':sum(x['service_site_candidate_cell']!=x['historic_cell_id'] for x in rows),'relocated_service_sites_with_historic_access_6pct':sum(x['service_site_candidate_cell']!=x['historic_cell_id'] and x.get('historic_center_access_from_service_site',{}).get('6') is not None for x in rows),'relocated_service_sites_with_historic_access_12pct':sum(x['service_site_candidate_cell']!=x['historic_cell_id'] and x.get('historic_center_access_from_service_site',{}).get('12') is not None for x in rows),'historic_cell_ids_unchanged':True,'urban_population_counts_not_changed':True,'facility_counts':tally(rows),'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in s.iterdir() if p.is_file()},'scope':'Candidate geometry only. Local 40km radial around historic hub, same candidate territory and no known other urban catchment; unassigned catchment not verified. Land access 4neighbor, coarse6/12%, candidate airport coarse 3x3 all land/sameowner relief150 or stricter50m, legacy relief/height separate. No real airport/port/rail geometry, tide or navigation, transport service or legal/capacity claim.'}
out.write_text(json.dumps({'summary':summary,'rows':rows},ensure_ascii=False,separators=(',',':')));print(json.dumps(summary,ensure_ascii=False,indent=2))
