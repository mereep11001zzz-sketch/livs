#!/usr/bin/env python3
"""WORLD122 exact coarse access screens for single, local-primary and multicentre scenarios.
python access.py W121_INPUTS POP_NPZ HEIGHT_BIN SITE_MAPPING TARGET10_MAPPING OUT_DIR
No actual modal network, travel time, facility, policy, urban redistribution, servicing or usability claim.
"""
from pathlib import Path
import sys,json,hashlib,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
s=Path(sys.argv[1]);popfile=Path(sys.argv[2]);zf=Path(sys.argv[3]);sf=Path(sys.argv[4]);tf=Path(sys.argv[5]);out=Path(sys.argv[6]);out.mkdir(parents=True,exist_ok=True);strict=len(sys.argv)>7 and sys.argv[7]=='strict'
def read(p):return json.load(open(p))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
z=np.fromfile(zf,'<i2');p=np.load(s/'combined-land-topology.npz');L=p['landmask'].ravel();T=np.load(s/'territorial-allocation-candidate.npz')['territorial_index_candidate'].ravel();U=np.load(s/'catchment-maps.npz')['new_hub_index'].ravel()
P=np.load(popfile);urban=P['urban_population'].ravel().astype(np.int64);rural=P['rural_population'].ravel().astype(np.int64);assert urban.sum()==350000000 and rural.sum()==150000000
hubs={r['hub_id']:r for r in read(s/'hubs.json')};site={r['hub_id']:r['site_cell_id'] for r in read(sf)};target={r['hub_id']:r['site_cell_id'] for r in read(tf)}
assert len(hubs)==397 and len(site)==50 and len(target)==10 and set(target)<=set(site) and all(target[h]==site[h] for h in target)
assert len(z)==4500000 and (z[L]>0).all()
for h,q in hubs.items():c=q['cell_id'];assert L[c] and U[c]==q['map_index']
for h,c in site.items():assert L[c] and T[c]==T[hubs[h]['cell_id']] and U[c]==hubs[h]['map_index'] and urban[c]>0
# Exact population sums for full assigned catchments. Preserve W105 assignments, no redistribution.
catch_pop=np.bincount(U,weights=urban,minlength=400).astype(np.int64)
assert all(catch_pop[x['map_index']]==x['land_connected_catchment_urban'] for x in hubs.values())
def km(a,b):
 a=np.asarray(a);b=np.asarray(b);r,c=np.divmod(a,3000);rr,cc=np.divmod(b,3000);la=np.arcsin(1-2*(r+.5)/1500);lt=np.arcsin(1-2*(rr+.5)/1500)
 return 2500*np.arcsin(np.clip(np.sqrt(np.sin((lt-la)/2)**2+np.cos(la)*np.cos(lt)*np.sin((cc-c)*np.pi/3000)**2),0,1))
def path(prev,idx,goal,glob):
 r=[int(goal)]
 while r[-1]!=idx:
  r.append(int(prev[r[-1]]));assert r[-1]>=0 and len(r)<=len(glob)
 p=glob[r[::-1]];d=km(p[:-1],p[1:]);g=abs(np.diff(z[p].astype(float)))/(10*d)
 return {'path_cells':p.tolist(),'distance_km':float(d.sum()),'maximum_coarse_grade_pct':float(g.max(initial=0))}
# Mode labels intentionally describe coarse threshold proxies, not actual infrastructure or durations.
MODES={'walk5_grade12':(12.,5.),'walk10_grade12':(12.,10.),'bus_road20_grade6':(6.,20.),'road40_grade6':(6.,40.),'road40_grade12':(12.,40.),'rail_alignment40_grade2p5':(2.5,40.)}
scenarios=['fixed_historic','service_only50','multi50','target10_service_only','target10_multi']
aggregate={k:{m:{'covered_urban':0,'historic_reachable_urban':0,'independent_service_only_urban':0} for m in MODES} for k in scenarios}
local_total=0;rows=[];paths_checked=0
for hid,h in hubs.items():
 c=h['cell_id'];S=site.get(hid,c);y,x=divmod(c,3000);r0=max(0,y-30);r1=min(1500,y+31);pole=max(abs(np.arcsin(1-2*(r0+.5)/1500)),abs(np.arcsin(1-2*(r1-.5)/1500)))
 half=min(1499,int(np.ceil(40/(2.618*np.cos(pole))))+4);cols=np.arange(x-half,x+half+1)%3000;H=r1-r0;W=len(cols)
 glob=(np.arange(r0,r1)[:,None]*3000+cols[None,:]).ravel();ids=np.arange(H*W).reshape(H,W);rad=km(c,glob)
 allowed=L[glob]&(T[glob]==T[c])&((U[glob]==h['map_index']) if strict else ((U[glob]==0)|(U[glob]==h['map_index'])))&(rad<=40+1e-9)
 m=allowed.reshape(H,W);lookup={int(v):i for i,v in enumerate(glob)}
 assert allowed[lookup[c]] and allowed[lookup[S]]
 ass=(U[glob]==h['map_index'])&(urban[glob]>0)&(rad<=40+1e-9)&(T[glob]==T[c]);weight=np.where(ass,urban[glob],0);local=int(weight.sum());local_total+=local
 k1=m[:,:-1]&m[:,1:];k2=m[:-1,:]&m[1:,:];a=np.r_[ids[:,:-1][k1],ids[:-1,:][k2]];b=np.r_[ids[:,1:][k1],ids[1:,:][k2]]
 u,v=glob[a],glob[b];d=km(u,v);g=abs(z[u].astype(float)-z[v])/(10*d)
 starts=[lookup[c],lookup[S]] if S!=c else [lookup[c]];distances={}
 for th in [2.5,6,12]:
  sel=g<=th;aa,bb,dd=a[sel],b[sel],d[sel]
  mat=coo_matrix((np.r_[dd,dd],(np.r_[aa,bb],np.r_[bb,aa])),shape=(len(glob),len(glob))).tocsr()
  dist,prev=dijkstra(mat,indices=starts,return_predecessors=True)
  d0=dist[0];d1=dist[1] if len(starts)>1 else d0
  connected=np.isfinite(d0[lookup[S]])
  p=None
  if connected:
   p=path(prev[0],starts[0],lookup[S],glob)
   assert p['maximum_coarse_grade_pct']<=th+1e-9 and p['path_cells'][0]==c and p['path_cells'][-1]==S
   paths_checked+=len(p['path_cells'])
  distances[th]=(d0,d1,p)
 r={'hub_id':hid,'country_id':h['country_id'],'historic_cell_id':c,'historic_height_m':int(z[c]),'local_service_cell_id':S,'local_service_height_m':int(z[S]),'has_candidate_service_site':hid in site,'target10_site':hid in target,'full_hub_assigned_urban_population':int(catch_pop[h['map_index']]),'local40km_assigned_urban':local,'local_urban_excluded_outside_radius_or_owner':int(catch_pop[h['map_index']])-local,'scenario_modes':{},'historic_to_site':{str(th):distances[th][2] for th in distances}}
 for mode,(th,radius) in MODES.items():
  a,b,p=distances[th];hist=(a<=radius+1e-9)&ass;service=(b<=radius+1e-9)&ass;union=hist|service;inter=hist&service
  # Population coverage is union of cells; geographic service component integrated only if actual route from historic center exists
  # within the mode's intended local distance. Different centres can both serve their own separate areas even when disconnected.
  linked=p is not None and p['distance_km']<=40+1e-9 # connection allowed within local 40km corridor, not mode service radius.
  hp=int(weight[hist].sum());sp=int(weight[service].sum());up=int(weight[union].sum());overlap=int(weight[inter].sum())
  vals={'historic_only':hp,'service_only':sp,'union':up,'overlap_not_double_counted':overlap,'historic_only_exclusive':int(weight[hist&~service].sum()),'service_only_exclusive':int(weight[service&~hist].sum()),'uncovered_local_urban':local-up,'site_linked_to_historic_by_grade_within40km':linked,'new_service_coverage_in_integrated_geographic_component':up-hp if linked else 0,'new_service_coverage_separate_component':up-hp if not linked else 0,'historic_to_site_distance_km':p['distance_km'] if p else None}
  assert up==hp+sp-overlap and up<=local
  r['scenario_modes'][mode]=vals
  for sc in scenarios:
   use=hid in (target if sc.startswith('target10') else site)
   if sc=='fixed_historic' or not use:v=hp;integrated=hp;sep=0
   elif 'service_only' in sc:v=sp;integrated=sp if linked else int(weight[service&hist].sum());sep=v-integrated
   else:v=up;integrated=up if linked else hp;sep=v-integrated
   q=aggregate[sc][mode];q['covered_urban']+=v;q['historic_reachable_urban']+=integrated;q['independent_service_only_urban']+=sep
 rows.append(r)
 if len(rows)%100==0:print('hubs',len(rows),flush=True)
for k,m in aggregate.items():
 for name,v in m.items():
  assert v['covered_urban']==v['historic_reachable_urban']+v['independent_service_only_urban']<=local_total
  v['not_covered_in_local_domain']=local_total-v['covered_urban'];v['coverage_pct_of_local_domain']=100*v['covered_urban']/local_total
  v['coverage_pct_of_all_urban']=100*v['covered_urban']/350000000
summary={'candidate_only':True,'access_mask_variant':'assigned_same_catchment_only' if strict else 'same_catchment_or_unassigned_land_as_traversable','height_sha256':sha(zf),'population_sha256':sha(popfile),'site_mapping_sha256':sha(sf),'target10_sha256':sha(tf),'catchment_sha256':sha(s/'catchment-maps.npz'),'territory_sha256':sha(s/'territorial-allocation-candidate.npz'),'combined_topology_sha256':sha(s/'combined-land-topology.npz'),'hubs_sha256':sha(s/'hubs.json'),'hubs_preserved':397,'urban_total':int(urban.sum()),'rural_total':int(rural.sum()),'assigned_catchment_urban_total':int(sum(catch_pop[x['map_index']] for x in hubs.values())),'local40km_sameowner_assigned_urban_denominator':local_total,'local_domain_excludes_assigned_urban':int(sum(catch_pop[x['map_index']] for x in hubs.values()))-local_total,'mode_definitions':MODES,'aggregate':aggregate,'path_cells_checked_for_actual_local_center_links':paths_checked,'limits':'Native coarse cell terrain/path distance screens only, not actual walking, bus/road operation, rail construction or travel time. No allocation/population changed. Local denominator only same-owner assigned urban cells within 40km of historic hub; unassigned traversable cells not treated as population. Separate service components explicitly retained; no inferred connecting bridge/tunnel.'}
out.joinpath('coverage-review.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));out.joinpath('hub-access-records.json').write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':')));print(json.dumps(summary,ensure_ascii=False,indent=2))
