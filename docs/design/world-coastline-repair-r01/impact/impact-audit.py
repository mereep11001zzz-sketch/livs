"""WORLD106 candidate coastline/territory impact; detects direct impacts, does not migrate or reassign."""
from pathlib import Path
import numpy as np
import json,csv,hashlib,sys,os
from collections import defaultdict
P=Path(__file__).resolve().parent
D=Path(os.environ.get('W106_DESIGN_ROOT','/workspace/scratch/b46886e90ef6/livs-geo-cache/docs/design'))
S=Path(os.environ.get('W106_SOURCE_ROOT','/tmp/livs-w106-source'))
read=lambda p:json.load(Path(p).open())
manifest=read(P/'source-manifest.json')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def blob(p):
 b=Path(p).read_bytes();return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
for rel,h in manifest['local_cache_files_exact_git_blob'].items():assert blob(D/rel)==h,rel
A=np.load(D/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index']
idx=read(D/'world-borders-r01/atlas-review.json')['id_grid_index'];assert A.shape==(1500,3000)
H,W=A.shape
p=np.load(S/'effective-physical.npz');L=p['landmask'];O=p['oceanmask'];assert np.array_equal(A>0,L) and not np.any(L&O)
oldpop=np.load(D/'world-population-r01/population-grid.npz')['population'];oldurb=np.load(D/'world-cities-r01/urban-grid.npz')['urban_population']
assert oldpop.sum()==500_000_000 and oldurb.sum()==350_000_000
pp=np.load(S/'W105-population.npz');newurb=pp['urban_population'];newrural=pp['rural_population'];newpop=newurb+newrural
assert newpop.sum()==500_000_000 and newurb.sum()==350_000_000
assert not np.any(oldpop[~L]) and not np.any(newpop[~L])
hubs0={x['hub_id']:x for x in csv.DictReader((D/'world-cities-r01/urban-centers.tsv').open(),delimiter='\t')}
q=read(P/'W105-hubs-projection.json');assert q['sha']==manifest['W105_hubs_projection_from_git_blob'];hubs105={x['hub_id']:x for x in q['rows']}
assert len(hubs0)==356 and len(hubs105)==397
assert blob(S/'W105-hubs.json')==q['sha']
assert blob(S/'W105-population.npz')=='844829ba2b6708448995513c26cace1117b650a0'
assert all(int(hubs0[k]['cell_id'])==hubs105[k]['cell_id'] and hubs0[k]['country_id']==hubs105[k]['country_id'] for k in hubs0)
brands=read(P/'W78-projection.json');assert brands['sha']==manifest['W78_projections_from_git_blob'] and len(brands['rows'])==224
T={r['hub_id']:r for r in read(D/'world-transport-r01/transport-terminals.json')}
roads=read(D/'world-transport-r01/road-corridors.json');seas=read(D/'world-transport-r01/sea-corridors.json');rails=read(D/'world-transport-r01/rail-corridor-candidates.json');airs=read(D/'world-transport-r01/air-link-candidates.json')
# W85 exact route replay: physical medium, path cell counts, original endpoint and jurisdiction sequence.
def expand(turns):
 out=[]
 for i,j in zip(turns,turns[1:]):
  y,x=divmod(i,W);z,t=divmod(j,W);dy=z-y;dx=(t-x+W//2)%W-W//2
  assert dy==0 or dx==0
  d=abs(dx)+abs(dy);q=[(y+k*int(np.sign(dy)))*W+(x+k*int(np.sign(dx)))%W for k in range(d+1)]
  if out:assert out[-1]==q[0];out.extend(q[1:])
  else:out.extend(q)
 return np.array(out or [turns[0]],dtype=np.int64)
def label_idx(v):
 return idx[int(v)] if 0<=int(v)<len(idx) else 'PENDING_REVIEW_'+str(int(v))
def seq(vals):
 out=[]
 for v in vals:
  k=label_idx(v)
  if not out or out[-1]!=k:out.append(k)
 return out
paths={};route_orig_checks=0
for r in roads+seas:
 path=expand(r['path_turn_cells']);pid=r['id'];f,t=T[r['from_hub']],T[r['to_hub']]
 assert len(path)==r['cell_count'];route_orig_checks+=1
 if r['mode']=='road':
  assert np.all(L.ravel()[path] & (A.ravel()[path]>0)&(A.ravel()[path]<173));route_orig_checks+=1
  assert path[0]==f['cell'] and path[-1]==t['cell'];route_orig_checks+=1
  v=seq(A.ravel()[path]);assert list(dict.fromkeys(v))==r['crossed_territories'] and len(v)-1==r['border_transitions'];route_orig_checks+=1
  paths[pid]=[('land',path)]
 else:
  assert np.all(O.ravel()[path]);route_orig_checks+=1
  assert path[0]==f['port_ocean_cell'] and path[-1]==t['port_ocean_cell'];route_orig_checks+=1
  lp=[expand(z) for z in r['port_access_paths']]
  for v,s in zip(lp,[f,t]):
   assert np.all(L.ravel()[v] & (A.ravel()[v]>0)&(A.ravel()[v]<173));assert v[0]==s['cell'] and v[-1]==s['port_land_cell'];route_orig_checks+=2
  paths[pid]=[('ocean',path),('land',lp[0]),('land',lp[1])]
for r in rails:
 assert r['road_corridor_reference'] in paths;route_orig_checks+=1
for r in airs:
 assert r['from_airport_cell']==T[r['from_hub']]['airport_cell'] and r['to_airport_cell']==T[r['to_hub']]['airport_cell'];route_orig_checks+=1
 assert all(L.ravel()[c] for c in [r['from_airport_cell'],r['to_airport_cell']]);route_orig_checks+=1
def loadpatch(p,territory_override=None):
 spec=str(p).split('::',1);filename=spec[0];key=spec[1] if len(spec)==2 else 'land'
 with np.load(filename,allow_pickle=False) as d:
  if 'physical_land_candidate' in d.files and 'territorial_index_candidate' in d.files:
   la=d['physical_land_candidate'];ta=d['territorial_index_candidate'];assert la.shape==ta.shape==A.shape
   affected=(la!=L)|(ta!=A);rr,cc=np.where(affected);land=la[affected];territory=ta[affected];ocean=None
   assert np.all((territory>=0)&(territory<=65535)) # retained removed-cell labels and pending buckets are explicit blockers
   return (rr*W+cc).astype('int64'),land,territory,ocean
  rr=d['rows'];cc=d['cols'];land=d[key];assert land.dtype==bool or np.all((land==0)|(land==1))
  if land.ndim==2 and rr.ndim==cc.ndim==1 and land.shape==(len(rr),len(cc)):
   rr,cc=np.meshgrid(rr,cc,indexing='ij')
  else:assert rr.shape==cc.shape==land.shape
  rr,cc,land=rr.ravel(),cc.ravel(),land.ravel().astype(bool)
  assert rr.dtype.kind in 'iu' and cc.dtype.kind in 'iu' and np.all((rr>=0)&(rr<H)) and np.all((cc>=0)&(cc<W))
  cells=(rr*W+cc).astype('int64');assert len(set(cells.tolist()))==len(cells)
  if 'original_land' in d.files:assert np.array_equal(d['original_land'].ravel(),L.ravel()[cells]),"regional baseline differs"
  territory=d['territory_index'].ravel() if 'territory_index' in d.files else None
  ocean=d['ocean'].ravel() if 'ocean' in d.files else None
  if territory is not None:
   assert territory.shape==cells.shape and territory.dtype.kind in 'iu' and np.all(territory>=0) # pending review codes are not sovereign IDs
  if ocean is not None:assert ocean.shape==cells.shape and not np.any(ocean&land)
 return cells,land,territory,ocean
def audit(cells,land,territory=None,ocean=None,label='candidate',regions=None):
 old=L.ravel()[cells];delta=cells[old!=land]
 removed=cells[old&~land];added=cells[~old&land]
 # If no explicit owner map, do not invent assignments to new land. "0" temporarily means unassigned/off-land.
 newA=A.ravel().copy();newA[removed]=0
 if territory is not None:newA[cells]=territory
 newL=L.ravel().copy();newL[cells]=land
 newO=O.ravel().copy()
 # Only new land necessarily invalidates sea paths. Removed land ocean continuity is provisional unless explicit ocean supplied.
 newO[added]=False
 if ocean is not None:newO[cells]=ocean
 territory_changed=cells[A.ravel()[cells]!=newA[cells]]
 ocean_changed=cells[O.ravel()[cells]!=newO[cells]]
 changed=np.unique(np.concatenate([delta,territory_changed,ocean_changed]))
 cset=set(changed.tolist());rset=set(removed.tolist());aset=set(added.tolist())
 domain=set(cells.tolist());near=set(cset)
 for x in cset:
  y,z=divmod(x,W)
  for dy,dx in [(-1,0),(1,0),(0,-1),(0,1)]:
   if 0<=y+dy<H:near.add((y+dy)*W+(z+dx)%W)
 country=defaultdict(lambda:dict(removed_cells=0,removed_W72_population=0,removed_W105_population=0,removed_W105_urban=0,removed_W105_rural=0,territory_reanchor_cells=0,territory_reanchor_W105_population=0))
 for x in removed:
  k=label_idx(A.ravel()[x]);d=country[k];d['removed_cells']+=1;d['removed_W72_population']+=int(oldpop.ravel()[x]);d['removed_W105_population']+=int(newpop.ravel()[x]);d['removed_W105_urban']+=int(newurb.ravel()[x]);d['removed_W105_rural']+=int(newrural.ravel()[x])
 for x in territory_changed:
  if x not in rset:
   oldk=label_idx(A.ravel()[x]);newk=label_idx(newA[x])
   if x in aset:
    if newk!='OCEAN':
     d=country[newk];d['newly_allocated_land_cells']=d.get('newly_allocated_land_cells',0)+1
   else:
    for k in set([oldk,newk]):
     d=country[k];d['territory_reanchor_cells']+=1;d['territory_reanchor_W105_population']+=int(newpop.ravel()[x])
 hs=[]
 for k,q in hubs105.items():
  x=q['cell_id'];s=[]
  if x in rset:s.append('land_removed')
  if x in set(territory_changed.tolist()):s.append('territory_changed')
  if x in near and not s:s.append('adjacent_changed_cell')
  if x in domain and not s:s.append('patch_scope_review_only')
  if s:hs.append({'hub_id':k,'country_id':q['country_id'],'cell_id':x,'W73_retained_hub':k in hubs0,'W105_catchment_urban':q['land_connected_catchment_urban'],'impact':s})
 hubids={h['hub_id'] for h in hs if set(h['impact'])&{'land_removed','territory_changed','adjacent_changed_cell'}}
 affected=[]
 for r in roads+seas:
  reasons=[];direct=0;medium=0
  for mode,path in paths[r['id']]:
   direct+=int(np.isin(path,changed).sum())
   invalid=(~newL[path]) if mode=='land' else (~newO[path])
   if mode=='land':invalid|=(newA[path]==0)|(newA[path]>=173)
   if invalid.any():medium+=int(invalid.sum())
   if mode=='land' and territory is not None and seq(A.ravel()[path])!=seq(newA[path]):reasons.append('jurisdiction_sequence_changed')
  if direct:reasons.append('path_or_port_access_intersects_changed_cell')
  if medium:reasons.append('prior_medium_or_land_owner_no_longer_satisfied')
  if r['from_hub'] in hubids or r['to_hub'] in hubids:reasons.append('endpoint_scope_changed')
  if reasons:affected.append({'route_id':r['id'],'mode':r['mode'],'from_hub':r['from_hub'],'to_hub':r['to_hub'],'from_country':r['from_country'],'to_country':r['to_country'],'changed_path_visits':direct,'invalid_old_medium_visits':medium,'impact':list(dict.fromkeys(reasons))})
 roadimpact={r['route_id'] for r in affected if r['mode']=='road'}
 for r in rails:
  if r['road_corridor_reference'] in roadimpact:affected.append({'route_id':r['id'],'mode':'rail','from_hub':r['from_hub'],'to_hub':r['to_hub'],'road_reference':r['road_corridor_reference'],'impact':['underlying_road_corridor_review']})
 for r in airs:
  reasons=[]
  for x in (r['from_airport_cell'],r['to_airport_cell']):
   if x in cset:reasons.append('airport_cell_changed')
   if not newL[x] or newA[x]==0:reasons.append('airport_land_or_owner_invalid')
   if x in near:reasons.append('airport_adjacent_changed')
  if r['from_hub'] in hubids or r['to_hub'] in hubids:reasons.append('linked_hub_changed')
  if reasons:affected.append({'route_id':r['id'],'mode':'air','from_hub':r['from_hub'],'to_hub':r['to_hub'],'impact':list(dict.fromkeys(reasons))})
 # Affected countries include owner, hub, route participants -> dependent brand review, not renaming.
 direct_c={c for c in country if c in idx[1:173]}
 scoped={idx[A.ravel()[x]] for x in cells if A.ravel()[x]>0 and A.ravel()[x]<173}
 hub_c={h['country_id'] for h in hs if h['hub_id'] in hubids}
 route_c={hubs105[r[k]]['country_id'] for r in affected for k in ('from_hub','to_hub')}
 candidates=sorted(direct_c|hub_c|route_c)
 b=[r for r in brands['rows'] if r['country_id'] in candidates or r['city_id'] in hubids]
 return dict(label=label,status='candidate impact only; no migration or adoption',patch_domain_cells=len(cells),land_added_cells=len(added),land_removed_cells=len(removed),territory_assignment_explicit=territory is not None,new_ocean_assignment_explicit=ocean is not None,ocean_changed_cells=len(ocean_changed),ocean_only_changed_cells=int(np.count_nonzero(L.ravel()[ocean_changed]==newL[ocean_changed])),unassigned_new_land_cells=int(np.count_nonzero((newA[added]==0)|(newA[added]>=len(idx)))),pending_bucket_new_land_cells=int(np.count_nonzero(newA[added]>=len(idx))),removed_cells_with_retained_owner_label=int(np.count_nonzero(newA[removed]>0)),territory_changed_cells=len(territory_changed),existing_land_reanchor_cells=int(np.count_nonzero(L.ravel()[territory_changed]&newL[territory_changed])),scope_countries=sorted(scoped),country_direct_impact=dict(country),removed_W72_population=int(oldpop.ravel()[removed].sum()),removed_W105_population=int(newpop.ravel()[removed].sum()),removed_W105_urban=int(newurb.ravel()[removed].sum()),removed_W105_rural=int(newrural.ravel()[removed].sum()),removed_population_cell_ids=removed[newpop.ravel()[removed]>0].tolist(),hubs=hs,affected_routes=affected,affected_country_design_review=candidates,dependent_brand_design_review=b,baseline_route_replay_checks=route_orig_checks)
def main(paths):
 for f in paths:
  patch=loadpatch(f);res=audit(*patch,label=str(f))
  base=f.split('::',1)[0];suffix='-'+f.split('::',1)[1] if '::' in f else '';tag=Path(base).parent.name.replace('livs-w106-','')+'-'+Path(base).stem+suffix
  (P/f'{tag}-impact.json').write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n')
  print(tag,{k:res[k] for k in ['land_added_cells','land_removed_cells','removed_W72_population','removed_W105_population','unassigned_new_land_cells']},'hubs',len(res['hubs']),'routes',len(res['affected_routes']),'brands',len(res['dependent_brand_design_review']))
if __name__=='__main__':main(sys.argv[1:])
