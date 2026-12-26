"""WORLD109 review: fixed W108 C/M and optional additional candidate height patches.
Usage python audit.py W108_TRANSPORT_SOURCE W109_SOURCE W108_HYDRO_WORK OUT [PATCH ...]
Additional patches relative to C: sparse cell_id/height_m or rows/cols/height_m.
"""
import numpy as np, pathlib, json,sys,hashlib
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from collections import defaultdict
s=pathlib.Path(sys.argv[1]); q=pathlib.Path(sys.argv[2]); h=pathlib.Path(sys.argv[3]); out=pathlib.Path(sys.argv[4]);out.mkdir(exist_ok=True)
def read(p):return json.load(open(p))
def hasharr(a):return hashlib.sha256(a.tobytes()).hexdigest()
review=read(q/'W108-review.json')
C0=np.load(s/'elevation-candidate.npz')['height_m'].copy();island=np.load(s/'island-patch.npz');r0,r1,c0,c1=island['crop'];C0[r0:r1,c0:c1]=island['height_m'];C=C0.copy();p=np.load(s/'terrain-C-patch.npz');C[p['rows'],p['cols']]=p['height_m'];C=C.ravel();M=C.copy();p=np.load(q/'M-W60-conditional-height-patch.npz');M[p['cell_id']]=p['height_m']
assert hasharr(C)==review['results']['C']['elevation_sha256'] and hasharr(M)==review['results']['M']['elevation_sha256']
assert np.array_equal(C,np.fromfile(h/'C-z.bin',np.int16)) and np.array_equal(M,np.fromfile(h/'M-z.bin',np.int16))
g=np.load(s/'combined-land-topology.npz');L=g['landmask'].ravel();O=g['largest_ocean_4near'].ravel()
T0=np.load(q/'W108-territory.npz');print(T0.files)
T=T0['territorial_index_candidate_177'].ravel() if 'territorial_index_candidate_177' in T0.files else T0['territorial_index_candidate'].ravel()
assert np.all(L[np.flatnonzero(T>0)]) # might have islands special? territory should match land
Z={'C':C,'M':M}
for file in sys.argv[5:]:
 p=np.load(file);z=C.copy()
 if 'cell_id' in p.files:z[p['cell_id']]=p['height_m']
 elif 'rows' in p.files:z[p['rows'].astype(np.int64)*3000+p['cols']]=p['height_m']
 else:raise ValueError(p.files)
 Z[pathlib.Path(file).stem]=z
hydro={name:{key:np.fromfile(h/f'{name}-{suffix}.bin',np.int32) for key,suffix in [('accum_cells','acc'),('next_cell','next'),('outlet_id','out'),('diagnostic_spill_m','spill')]} for name in ['C','M']}
for name,a in hydro.items():
 for key,v in a.items():
  assert hasharr(v)==review['results'][name]['arrays_sha256'][key],(name,key,hasharr(v))
# Optional local-correction candidate arrays; verify decoded terrain against supplied patch,
# and record actual array hashes for comparison against terrain team's separately published hashes.
if len(sys.argv)>5:
 for file in sys.argv[5:]:
  name=pathlib.Path(file).stem
  if not name.startswith('L-'):continue
  wd=pathlib.Path(file).parent.parent/'livs-w109-terrain-work'
  if (wd/'L-acc.bin').exists():
   assert np.array_equal(Z[name],np.fromfile(wd/'L-z.bin',np.int16))
   hydro[name]={key:np.fromfile(wd/f'L-{suffix}.bin',np.int32) for key,suffix in [('accum_cells','acc'),('next_cell','next'),('outlet_id','out'),('diagnostic_spill_m','spill')]}
   assert all(v.size==len(C) for v in hydro[name].values())
def edgekm(a,b):
 a=np.asarray(a);b=np.asarray(b);r,c=np.divmod(a,3000);rr,cc=np.divmod(b,3000);la=np.arcsin(1-2*(r+.5)/1500);lt=np.arcsin(1-2*(rr+.5)/1500)
 return 2500*np.arcsin(np.clip(np.sqrt(np.sin((lt-la)/2)**2+np.cos(la)*np.cos(lt)*np.sin((cc-c)*np.pi/3000)**2),0,1))
def grades(z,p):
 p=np.asarray(p);v=z[p].astype(float)
 return abs(np.diff(v))/(10*edgekm(p[:-1],p[1:])) if len(p)>1 else np.array([])
def pathstats(p,medium):
 p=np.asarray(p,dtype=int);mask=L if medium=='land' else O;r,c=np.divmod(p,3000);assert np.all(abs(np.diff(r))+np.minimum(abs(np.diff(c)),3000-abs(np.diff(c)))==1)
 result={'cells':len(p),'distance_km':round(float(edgekm(p[:-1],p[1:]).sum()),3),'medium_violations':int((~mask[p]).sum()),'variants':{}}
 for n,z in Z.items():
  a=z[p];d={'minmax_m':[int(a.min()),int(a.max())],'changed_cells_from_C':int((a!=C[p]).sum())}
  if medium=='land':
   gg=grades(z,p);d.update({'max_grade_pct':round(float(gg.max()),4) if len(gg) else None,'edges_over_2_5_3_6_12pct':[int((gg>th).sum()) for th in [2.5,3,6,12]]})
   if n in hydro:d['accum_ge100_ge1000_cells']=[int((hydro[n]['accum_cells'][p]>=th).sum()) for th in [100,1000]]
  result['variants'][n]=d
 return result
# old turn cells use longitude wrap where appropriate.
def expand(turn):
 p=[int(turn[0])]
 for a,b in zip(turn,turn[1:]):
  r,c=divmod(a,3000);rr,cc=divmod(b,3000)
  if c==cc:
   step=3000 if rr>r else -3000;p.extend(range(a+step,b+step,step))
  elif r==rr:
   delta=(cc-c+1500)%3000-1500;step=1 if delta>0 else -1;p.extend(r*3000+(c+step*k)%3000 for k in range(1,abs(delta)+1))
  else:raise ValueError((a,b))
 return p
hubs=read(s/'hubs.json');hm={x['hub_id']:x for x in hubs};terms={x['hub_id']:x for x in read(s/'transport-terminals.json')};focus=['P061-U03','P095-U01','P102-W105-C01','P129-W105-C01'];focuscells=np.array([hm[x]['cell_id'] for x in focus]);assert len(hubs)==397 and L[[x['cell_id'] for x in hubs]].all()
def near(p):
 p=np.asarray(p);r,c=np.divmod(p,3000);rr,cc=np.divmod(focuscells,3000)
 return [focus[i] for i in range(4) if ((abs(r-rr[i])<=5)&(abs(c-cc[i])<=5)).any()]
def affected(p):
 p=np.array(p);return any((z[p]!=C[p]).any() for k,z in Z.items() if k!='C')
route_records={};checks=0;allcounts=defaultdict(int)
def route_record(id,parts,endpoints):
 global checks
 allcounts['route_count']+=1;stats={};rr=[]
 for j,(p,m) in enumerate(parts):
  g=pathstats(p,m);checks+=2*len(p)-1;stats[str(j)]={'medium':m,**g};rr.extend(p)
 allcounts['path_cells']+=len(rr)
 nears=near(rr);related=[v for v in endpoints if v in focus]
 changed=affected(rr)
 invalid=sum(v['medium_violations'] for v in stats.values())
 if invalid:allcounts['medium_violation_route_count']+=1
 if changed:allcounts['changed_route_count']+=1
 if near(rr) or related:allcounts['focus_route_count']+=1
 if changed or related or nears or invalid:route_records[id]={'endpoints':endpoints,'affected_height':changed,'focus_near_5_cells':nears,'focus_endpoints':related,'segments':stats}
roads=read(s/'road-corridors.json');sea=read(s/'sea-corridors.json');rails=read(q/'rail-corridor-candidates.json');air=read(s/'air-link-candidates.json')
bad={x['route_id'] for x in read(s/'final-territorial-allocation-candidate-impact.json')['affected_routes'] if x['mode']=='sea'}
for e in roads:
 p=expand(e['path_turn_cells']);assert len(p)==e['cell_count'];route_record(e['id'],[(p,'land')],[e['from_hub'],e['to_hub']])
for e in sea:
 p=expand(e['path_turn_cells']);assert len(p)==e['cell_count'];route_record(e['id'],[(p,'sea')]+[(expand(a),'land') for a in e['port_access_paths']],[e['from_hub'],e['to_hub']])
assert {x for x,v in route_records.items() if any(s['medium_violations'] for s in v['segments'].values())}==bad
for e in rails:
 if e['road_corridor_reference'] in route_records:route_records[e['road_corridor_reference']].setdefault('rail_reference_ids',[]).append(e['id'])
for e in air:
 a=[e['from_airport_cell'],e['to_airport_cell']]
 route_record(e['id'],[([v],'land') for v in a],[e['from_hub'],e['to_hub']])
# old terminal access paths separately, and actual 3x3 coarse relief.
for id,t in terms.items():
 for key in ['road_connector_turn_cells','airport_connector_turn_cells']:
  if t.get(key):route_record('TERMINAL-'+id+'-'+key,[(expand(t[key]),'land')],[id])
w108=read(q/'W108-routes-all22.json')
for r in w108['candidate_routes']:
 for k in ['old_port_reroute','same_owner_shore_replacement','best_shortlisted_shore_replacement','direct_land_candidate']:
  v=r[k]
  if v:
   pp=[(v['cells'],'land')] if k=='direct_land_candidate' else [(v['from_access']['cells'],'land'),(v['sea']['cells'],'sea'),(v['to_access']['cells'],'land')]
   route_record('W108-'+r['route_id']+'-'+k,pp,[r['from_hub'],r['to_hub']])
# W107 retained priority routes
for r in read(s/'routes.json')['candidate_routes']:
 for k,v in r['land_candidates'].items():
  if v:route_record('W107-'+r['hub_id']+'-'+k,[(v['cells'],'land')],[r['hub_id'],v['target']])
 v=r['sea_feeder']
 if v:route_record('W107-'+r['hub_id']+'-sea',[(v['source_land']['cells'],'land'),(v['sea']['cells'],'sea'),(v['target_land']['cells'],'land')],[r['hub_id'],v['target']])
# Local same-candidate-country land paths; exact 3%,6%,12% maximum coarse edge grade sensitivity;
# shortest path unconstrained and each threshold, one old hub per best reachable distance.
def access(hid):
 hub=hm[hid];cell=hub['cell_id'];rr,cc=divmod(cell,3000);r0=max(0,rr-160);r1=min(1500,rr+161);c0=max(0,cc-220);c1=min(3000,cc+221);W=c1-c0
 ids=np.arange((r1-r0)*W).reshape(r1-r0,W);glob=(np.arange(r0,r1)[:,None]*3000+np.arange(c0,c1)[None,:]).ravel();mask=(L&(T==T[cell])).reshape(1500,3000)[r0:r1,c0:c1]
 v1=mask[:,:-1]&mask[:,1:];v2=mask[:-1,:]&mask[1:,:];u=np.r_[ids[:,:-1][v1],ids[:-1,:][v2]];v=np.r_[ids[:,1:][v1],ids[1:,:][v2]];a,b=glob[u],glob[v];w=edgekm(a,b)
 def loc(c):
  r,c=divmod(c,3000);return (r-r0)*W+c-c0 if r0<=r<r1 and c0<=c<c1 else None
 s=loc(cell);others=[(id,loc(t['cell'])) for id,t in terms.items() if id!=hid and t['country_id']==hub['country_id'] and loc(t['cell']) is not None]
 result={'crop':[r0,r1,c0,c1],'same_owner_candidate_old_targets':[id for id,_ in others],'variants':{}}
 for name,z in Z.items():
  gg=abs(z[a].astype(float)-z[b])/(10*w);rr={}
  for limit in (None,3,6,12):
   k=np.ones(len(u),bool) if limit is None else gg<=limit;uu,vv,ww=u[k],v[k],w[k]
   mat=coo_matrix((np.r_[ww,ww],(np.r_[uu,vv],np.r_[vv,uu])),shape=(len(glob),len(glob))).tocsr()
   d,p=dijkstra(mat,indices=s,return_predecessors=True);choices=[(float(d[j]),id,j) for id,j in others if np.isfinite(d[j])]
   if not choices:rr[str(limit)]=None;continue
   cost,id,j=min(choices);path=[int(j)]
   while path[-1]!=s:path.append(int(p[path[-1]]));assert path[-1]>=0 and len(path)<=len(glob)
   route=glob[path[::-1]];assert L[route].all() and (T[route]==T[cell]).all()
   met=pathstats(route,'land');rr[str(limit)]={'target':id,'path_cells':list(map(int,route)),'distance_km':round(cost,3),'max_grade_pct':met['variants'][name]['max_grade_pct']}
  result['variants'][name]=rr
 return result
hubrecs=[]
for hid in focus:
 hub=hm[hid];cell=hub['cell_id'];r,c=divmod(cell,3000);neigh=np.array([rr*3000+cc for rr in range(r-2,r+3) for cc in range(c-2,c+3)]);land=neigh[L[neigh]]
 rec={'hub_id':hid,'country_id':hub['country_id'],'cell_id':cell,'position':[hub['longitude'],hub['latitude']],'urban_at_cell_candidate':hub['urban_at_cell'],'catchment_urban_candidate':hub['land_connected_catchment_urban'],'water_context':hub['water_context'],'coast_context':hub['coast_context'],'height_variants':{},'hydro':{},'local_5x5_land_count':len(land),'same_owner_access':access(hid)}
 for name,z in Z.items():
  rec['height_variants'][name]={'cell_height_m':int(z[cell]),'nearby_land_height_minmax_m':[int(z[land].min()),int(z[land].max())],'nearby_cells_changed_from_C':int((z[land]!=C[land]).sum()),'hub_preserved_position':True}
 for name,a in hydro.items():
  rec['hydro'][name]={k:int(v[cell]) for k,v in a.items()}
  rec['hydro'][name]['upstream_plus_cell_km2']=round(rec['hydro'][name]['accum_cells']*4.363323129985824,3)
  rec['hydro'][name]['spill_above_land_m']=int(a['diagnostic_spill_m'][cell]-Z[name][cell])
 if hid in terms:
  t=terms[hid];a=t.get('airport_cell');rec['airport_candidate']=None if a is None else {'cell_id':a,'variants':{}}
  if a is not None:
   ar,ac=divmod(a,3000);co=np.array([i*3000+j for i in range(ar-1,ar+2) for j in range(ac-1,ac+2)]);co=co[L[co]]
   for name,z in Z.items():
    rec['airport_candidate']['variants'][name]={'height_m':int(z[a]),'3x3_land_relief_m':int(z[co].max()-z[co].min())}
 hubrecs.append(rec)
# W60 vs W51 overlap with W71 patch rectangle; compare exact excluded 7, N08 hubs and any old paths.
w51=np.load(s/'elevation-candidate.npz')['height_m'].ravel();w60=np.load(q/'world-water-terrain-r01_elevation-candidate.npz')['height_m'].ravel()
assert np.count_nonzero(w51!=w60)==943
cells=np.flatnonzero(w51!=w60);r,c=np.divmod(cells,3000);r0,r1,c0,c1=island['crop'];cells=cells[(r>=r0)&(r<r1)&(c>=c0)&(c<c1)];assert len(cells)==7
overlap=[]
for cell in cells:
 nearh=sorted([(float(edgekm(cell,x['cell_id'])),x['hub_id']) for x in hubs if x['country_id']=='N08'])[:1]
 overlap.append({'cell_id':int(cell),'old_W51_m':int(w51[cell]),'W60_m':int(w60[cell]),'W71_effective_C_m':int(C[cell]),'M_m':int(M[cell]),'land':bool(L[cell]),'nearest_N08_hub':nearh[0][1],'distance_km':round(nearh[0][0],3),'direct_hub_hit':bool(cell in [x['cell_id'] for x in hubs])})
overlap_hits=[]
for e in roads+sea:
 pp=expand(e['path_turn_cells'])
 if e['mode']=='sea':
  for a in e['port_access_paths']:pp.extend(expand(a))
 if set(pp)&set(cells):overlap_hits.append(e['id'])
for t in terms.values():
 for k in ('road_connector_turn_cells','airport_connector_turn_cells'):
  if t.get(k) and set(expand(t[k]))&set(cells):overlap_hits.append(t['hub_id']+'-'+k)
summary={'fixed_input_commit':'8b298edab8733e044cf81ce68df84f2ab5e67f0c','elevation_sha256':{k:hasharr(z) for k,z in Z.items()},'hydro_SHA_verified_against_W108_C_M':True,'hydro_array_sha256':{n:{k:hasharr(v) for k,v in a.items()} for n,a in hydro.items()},'focus_hubs':hubrecs,'route_counts':dict(allcounts),'route_medium_adjacency_checks':checks,'retained_route_rows':route_records,'W71_7_excluded_cells':overlap,'W71_excluded_old_path_hits':overlap_hits,'input_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for d in (s,q) for p in d.iterdir() if p.is_file()},'limits':'No local elevation survey, flood depth, river discharge, actual road construction, airport, port or structure evidence. Upstream count is not discharge; spill is diagnostic, not flood stage.'}
json.dump(summary,open(out/'review.json','w'),indent=2)
print('route counts',dict(allcounts),'checks',checks,'overlap hits',overlap_hits)
for r in hubrecs: print(r['hub_id'],r['height_variants'],r['hydro'], {k:{t:val and [val['target'],val['distance_km'],val['max_grade_pct']] for t,val in v.items()} for k,v in r['same_owner_access']['variants'].items()}, flush=True)
