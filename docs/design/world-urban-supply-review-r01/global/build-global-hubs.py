#!/usr/bin/env python3
"""Land-connected hub catchment diagnostics, not roads or city capacity.
Usage: python build-global-hubs.py DESIGN_ROOT POPULATION_NPZ W104_REGRESSION_JSON W104_COUNTRY_CSV RESOURCE_ORIGINAL_NPZ OUT_DIR
Optional last argument local candidate hubs JSON list of {country_id,hub_id,cell_id}.
"""
import sys,csv,json,hashlib
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra,connected_components
D,P,R,C,N,O=map(Path,sys.argv[1:7]); O.mkdir(parents=True,exist_ok=True)
local=json.load(open(sys.argv[7])) if len(sys.argv)>7 else []
atlas=np.load(D/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index']
pop=np.load(P); urban=pop['urban_population']; rural=pop['rural_population']
assert atlas.shape==urban.shape==rural.shape==(1500,3000)
assert urban.sum()==350_000_000 and rural.sum()==150_000_000
assert np.all(urban>=0) and np.all(rural>=0) and not ((atlas==0)&((urban+rural)>0)).any()
H,W=atlas.shape; RADIUS=1250.; AREA=4*np.pi*RADIUS**2/(H*W)
reg=json.load(open(R))['rows']; comp={r['raw_id']:r for r in csv.DictReader(open(C,encoding='utf-8-sig'))}
old=list(csv.DictReader(open(D/'world-cities-r01/urban-centers.tsv'),delimiter='\t'))
names=list(csv.DictReader(open(D/'world-cities-r01/names.tsv'),delimiter='\t'))
assert len(names)==len(reg)==len(comp)==172 and len(old)==356
resources=np.load(N); patch=np.load(D/'world-minashiro-r01/nature-patch.npz'); crop=tuple(slice(int(a),int(b)) for a,b in (patch['crop'][:2],patch['crop'][2:]))
def fld(k):
 a=resources[k].astype(bool); a[crop][patch['island_mask']]=patch[k][patch['island_mask']]; return a.ravel()
water=fld('waterbody_near')|fld('drainage_near'); coast=fld('coast_near')
uu=urban.ravel(); rr=rural.ravel(); aa=atlas.ravel()
lat=np.arcsin(1-2*(np.arange(H)+.5)/H)
def coord(cell):
 y,x=divmod(int(cell),W);return round((x+.5)*360/W-180,6),round(float(np.degrees(lat[y])),6)
roads=json.load(open(D/'world-transport-r01/road-corridors.json')); seas=json.load(open(D/'world-transport-r01/sea-corridors.json'))
route_by={r['hub_id']:[] for r in old}
for route in roads+seas:
 if route['from_country']==route['to_country'] and not route.get('country_entry_permission_required',False):
  route_by[route['from_hub']].append(route['id']);route_by[route['to_hub']].append(route['id'])
old_map=np.zeros(atlas.shape,np.uint16); new_map=np.zeros(atlas.shape,np.uint16)
out=[]; hubs_all=[]; component_rows=[]; oldid_seq={r['hub_id']:i+1 for i,r in enumerate(old)}
new_seq=356
checks=0
def check(c,label):
 global checks
 checks+=1
 if not c: raise AssertionError(label)
for k,(name,rg) in enumerate(zip(names,reg),1):
 cid=name['id'];check(cid==rg['country_id'],cid)
 cells=np.flatnonzero(aa==k); n=len(cells); y,x=np.divmod(cells,W); us=uu[cells]; rs=rr[cells]; c=comp[cid]
 check(int(us.sum())==int(c['candidate_urban']),cid+' urban')
 check(int(rs.sum())==int(c['candidate_rural']),cid+' rural')
 # 4-connected topology; explicit longitude wrap; spherical distances, no diagonal corner penetration.
 I=[];J=[];V=[]
 for neighbor,valid in [(y*W+(x+1)%W,np.ones(n,dtype=bool)),((y+1)*W+x,y<H-1)]:
  ix=np.searchsorted(cells,neighbor); safe=np.minimum(ix,n-1); ok=valid&(ix<n)&(cells[safe]==neighbor)
  a=np.flatnonzero(ok); b=ix[ok]
  y2,x2=np.divmod(cells[b],W)
  delta=(x2-x[a]+W//2)%W-W//2
  dist=2*RADIUS*np.arcsin(np.sqrt(np.sin((lat[y2]-lat[y[a]])/2)**2+np.cos(lat[y2])*np.cos(lat[y[a]])*np.sin(delta*np.pi/W)**2))
  I.extend([a,b]);J.extend([b,a]);V.extend([dist,dist])
 graph=coo_matrix((np.concatenate(V),(np.concatenate(I),np.concatenate(J))),shape=(n,n)).tocsr()
 num,labels=connected_components(graph,directed=False)
 component_u=np.bincount(labels,weights=us,minlength=num).astype(np.int64)
 component_r=np.bincount(labels,weights=rs,minlength=num).astype(np.int64)
 component_cells=np.bincount(labels,minlength=num)
 prior=[r for r in old if r['country_id']==cid]; idx=np.searchsorted(cells,[int(r['cell_id']) for r in prior]).tolist()
 check(all(cells[i]==int(p['cell_id']) for i,p in zip(idx,prior)),cid+' old identities')
 old_len=len(idx); target=max(old_len,int(rg['W73_formula_candidate_budget']))
 def nearest(ii):
  dist,_,src=dijkstra(graph,directed=False,indices=ii,min_only=True,return_predecessors=True);return dist,src
 olddist,oldsrc=nearest(idx); old_ids={i:oldid_seq[p['hub_id']] for i,p in zip(idx,prior)}
 old_lut=np.zeros(n,np.uint16)
 for i,seq in old_ids.items():old_lut[i]=seq
 mask=(us>0)&(oldsrc>=0);old_map.ravel()[cells[mask]]=old_lut[oldsrc[mask]]
 new=[]; specs=[v for v in local if v['country_id']==cid]; skip=cid in ('N08','N10')
 # Representative local evidence takes precedence, no duplicate or silent ID reuse.
 for spec in specs:
  cell=int(spec['cell_id']); j=int(np.searchsorted(cells,cell));check(j<n and cells[j]==cell and j not in idx,cid+' local site')
  idx.append(j);new.append((j,spec['hub_id'],'local-review'))
 if not skip:
  while len(idx)<target:
   dist,src=nearest(idx); represented=set(labels[idx]); disconnected=np.array([i not in represented for i in range(num)])
   # Largest disconnected component with meaningful urban demand first.
   viable=(us>0)&(~np.isin(np.arange(n),idx))
   uncovered=np.where(disconnected,component_u,0)
   if uncovered.max()>=max(10000,0.01*int(us.sum())):
    selcomp=int(np.argmax(uncovered)); eligible=viable&(labels==selcomp)
    merit=np.log1p(us)+.8*water[cells]+.3*coast[cells]
   else:
    separation=min(32.,max(4.,np.sqrt(float(c['area_km2'])/target)/4))
    eligible=viable&np.isfinite(dist)&(dist>=separation)
    merit=np.log1p(us)+1.1*np.log1p(np.minimum(dist,250))+.8*water[cells]+.3*coast[cells]
   if not eligible.any():break
   j=int(np.argmax(np.where(eligible,merit,-np.inf)));idx.append(j)
   new.append((j,f'{cid}-W105-C{len(new)+1:02d}','global-screen'))
 newdist,newsrc=nearest(idx)
 check(np.all(newdist<=olddist+1e-6),cid+' unreachable not worsened')
 new_lut=old_lut.copy(); new_rows=[]
 for j,hid,kind in new:
  new_seq+=1;new_lut[j]=new_seq;new_rows.append((j,hid,kind,new_seq))
 mask=(us>0)&(newsrc>=0);new_map.ravel()[cells[mask]]=new_lut[newsrc[mask]]
 uc_old=int(us[oldsrc<0].sum());uc_new=int(us[newsrc<0].sum())
 for j,hid,kind,seq in [(j,p['hub_id'],'retained',oldid_seq[p['hub_id']]) for j,p in zip(idx[:old_len],prior)]+new_rows:
  sel=newsrc==j;lon,la=coord(cells[j])
  hubs_all.append(dict(country_id=cid,hub_id=hid,kind=kind,cell_id=int(cells[j]),longitude=lon,latitude=la,map_index=seq,urban_at_cell=int(us[j]),land_connected_catchment_urban=int(us[sel].sum()),same_country_land_component=int(labels[j]),water_context=bool(water[cells[j]]),coast_context=bool(coast[cells[j]]),existing_domestic_route_candidates=route_by.get(hid,[]),operational_travel_verified=False,actual_capacity_verified=False))
 # Only components populated or with hub; no fake cross-water commuting.
 has_old=np.unique(labels[idx[:old_len]]);has_new=np.unique(labels[idx])
 for l in np.flatnonzero((component_u+component_r>0)|np.isin(np.arange(num),has_old)):
  component_rows.append(dict(country_id=cid,component=int(l),cells=int(component_cells[l]),urban=int(component_u[l]),rural=int(component_r[l]),retained_hubs=int(np.sum(labels[idx[:old_len]]==l)),all_hubs=int(np.sum(labels[idx]==l))))
 check(sum(int(us[newsrc==j].sum()) for j in idx)+uc_new==int(us.sum()),cid+' catchment')
 check(sum(int(us[oldsrc==j].sum()) for j in idx[:old_len])+uc_old==int(us.sum()),cid+' baseline catchment')
 out.append(dict(country_id=cid,real_model=rg['real_model'],livs_name=rg['livs_name'],urban=int(us.sum()),rural=int(rs.sum()),land_components=int(num),old_hubs=old_len,formula_budget=int(rg['W73_formula_candidate_budget']),retained_target=target,new_hub_proposals=len(new),old_unconnected_urban=uc_old,new_unconnected_urban=uc_new,old_land_connected_mean_distance_km=round(float(np.average(olddist[np.isfinite(olddist)],weights=us[np.isfinite(olddist)])),3) if int(us[np.isfinite(olddist)].sum()) else None,new_land_connected_mean_distance_km=round(float(np.average(newdist[np.isfinite(newdist)],weights=us[np.isfinite(newdist)])),3) if int(us[np.isfinite(newdist)].sum()) else None,operational_access_verified=False,location_status='local-review' if skip else 'global-screen'))
check(len(set(r['hub_id'] for r in hubs_all))==len(hubs_all),'hub id unique')
check(len(set(r['cell_id'] for r in hubs_all))==len(hubs_all),'hub cell unique')
check(len([r for r in hubs_all if r['kind']=='retained'])==356,'all retained')
check(int(urban[old_map==0].sum())==sum(r['old_unconnected_urban'] for r in out),'old map')
check(int(urban[new_map==0].sum())==sum(r['new_unconnected_urban'] for r in out),'new map')
for file,rows in [('countries.json',out),('hubs.json',hubs_all),('components.json',component_rows)]:
 (O/file).write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':'))+'\n')
np.savez_compressed(O/'catchment-maps.npz',old_hub_index=old_map,new_hub_index=new_map)
v=dict(scope='four-neighbor same-country land topology only, not actual routes, capacity, travel time, or city footprints',checks=checks,failed=0,countries=172,retained=356,new_sites=len(hubs_all)-356,formula_new_gap=sum(r['retained_target']-r['old_hubs']-r['new_hub_proposals'] for r in out),candidate_urban=350000000,old_unconnected_urban=sum(r['old_unconnected_urban'] for r in out),new_unconnected_urban=sum(r['new_unconnected_urban'] for r in out),population_npz_sha256=hashlib.sha256(P.read_bytes()).hexdigest(),source_csv_sha256=hashlib.sha256(C.read_bytes()).hexdigest(),component_rows=len(component_rows))
(O/'validation.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n');print(v)
