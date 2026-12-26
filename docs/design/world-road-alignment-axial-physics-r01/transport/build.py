#!/usr/bin/env python3
"""World119 actual coarse transport grade/deck/reroute screen. No facility or viability claim.
python build.py RECOVERED INPUT_DIR OUT_DIR [K4_Z_BIN K4_HYDRO_PREFIX]
"""
import numpy as np,sys,json,pathlib,hashlib,csv
from scipy.ndimage import distance_transform_edt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.optimize import linprog
from collections import defaultdict
base=pathlib.Path(sys.argv[1]);s=base/'routes-source';t=base/'terrain-base';inputs=pathlib.Path(sys.argv[2]);out=pathlib.Path(sys.argv[3]);out.mkdir(exist_ok=True)
def load(p):return json.load(open(p))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
R=1250.;H=1500;W=3000;N=H*W
def arr(p,dt):return np.fromfile(p,dt)
L=arr(t/'D-land.bin','u1').astype(bool);O=arr(t/'D-sea.bin','u1').astype(bool);assert L.sum()==1664541 and not (L&O).any()
T=np.load(inputs/'territorial-allocation-candidate.npz')['territorial_index_candidate'].ravel()
Z={k:arr(t/f'{k}-z.bin','<i2') for k in ['D','F','K2','K3']}
hydro={k:{j:arr(t/f'{k}-{j}.bin','<i4') for j in ('acc','spill','next','out')} for k in Z}
if len(sys.argv)>4:
 Z['K4']=arr(pathlib.Path(sys.argv[4]),'<i2')
 if len(sys.argv)>5:
  h=pathlib.Path(sys.argv[5]);hydro['K4']={j:arr(pathlib.Path(str(h)+f'-{j}.bin'),'<i4') for j in ('acc','spill','next','out')}
 assert len(Z['K4'])==N
for k,z in Z.items():assert (z[L]>0).all() and np.array_equal(z[~L],Z['D'][~L]),k
hubs=load(s/'hubs.json');assert len(hubs)==397 and len({x['hub_id'] for x in hubs})==397
hidx=np.array([x['cell_id'] for x in hubs]);assert L[hidx].all()
def km(x,y):
 x=np.asarray(x);y=np.asarray(y);r,c=np.divmod(x,W);rr,cc=np.divmod(y,W);la=np.arcsin(1-2*(r+.5)/H);lt=np.arcsin(1-2*(rr+.5)/H)
 return 2*R*np.arcsin(np.clip(np.sqrt(np.sin((lt-la)/2)**2+np.cos(la)*np.cos(lt)*np.sin((cc-c)*np.pi/W)**2),0,1))
def expand(turn):
 a=[int(turn[0])]
 for x,y in zip(turn,turn[1:]):
  r,c=divmod(x,W);rr,cc=divmod(y,W)
  if c==cc:
   step=W if y>x else -W;a.extend(range(x+step,y+step,step))
  elif r==rr:
   d=(cc-c+W//2)%W-W//2;step=1 if d>0 else -1;a.extend(r*W+(c+k*step)%W for k in range(1,abs(d)+1))
  else:raise ValueError((x,y))
 return a
checks=0
def spatial(p):
 p=np.asarray(p,np.int32);rr,cc=np.divmod(p,W)
 assert np.all(abs(np.diff(rr))+np.minimum(abs(np.diff(cc)),W-abs(np.diff(cc)))==1)
 return p,km(p[:-1],p[1:])
def stat(p,medium):
 global checks
 p,ds=spatial(p);m=L if medium=='land' else O;checks+=2*len(p)-1
 a={'cells':len(p),'distance_km':round(float(ds.sum()),6),'medium_violations':int((~m[p]).sum()),'variants':{}}
 for k,z in Z.items():
  v=z[p].astype(float);q={'height_minmax_m':[int(v.min()),int(v.max())]}
  if medium=='land':
   g=abs(np.diff(v))/(10*ds)
   q.update({'max_grade_pct':float(g.max(initial=0)),'over_2p5_3_6_12':[int((g>th).sum()) for th in (2.5,3,6,12)]})
   if k in hydro:
    f=hydro[k];q.update({'acc_ge100_ge1000':[int((f['acc'][p]>=i).sum()) for i in (100,1000)],'spill_positive_cells':int((f['spill'][p]>z[p]).sum()),'max_diagnostic_spill_above_z_m':int(np.maximum(f['spill'][p]-z[p],0).max(initial=0))})
  else:q.update({'coarse_candidate_depth_minmax_m':[int(-v.max()),int(-v.min())]})
  a['variants'][k]=q
 return a
road=load(s/'road-corridors.json');sea=load(s/'sea-corridors.json');terms=load(s/'transport-terminals.json')
segments=[];fixed={}
def add(id,p,m,group):
 p=np.array(p,np.int32);a=stat(p,m);a.update(id=id,medium=m,group=group);segments.append(a)
 if group=='W85-road':fixed[id]=p
for e in road:
 p=expand(e['path_turn_cells']);assert len(p)==e['cell_count'];add(e['id'],p,'land','W85-road')
for e in sea:
 p=expand(e['path_turn_cells']);assert len(p)==e['cell_count'];add(e['id'],p,'sea','W85-sea')
 for i,a in enumerate(e['port_access_paths']):add(e['id']+'-access'+str(i),expand(a),'land','W85-port-access')
for e in terms:
 for k in ['road_connector_turn_cells','airport_connector_turn_cells']:
  if e.get(k):add(e['hub_id']+'-'+k,expand(e[k]),'land','W85-terminal')
for e in load(s/'routes.json')['candidate_routes']:
 for k,v in e['land_candidates'].items():
  if v:add('W107-'+e['hub_id']+'-'+k,v['cells'],'land','W107')
 if e['sea_feeder']:
  for k in ['source_land','sea','target_land']:add('W107-'+e['hub_id']+'-'+k,e['sea_feeder'][k]['cells'],'sea' if k=='sea' else 'land','W107')
w=load(inputs/'routes-all22.json')
for e in w['candidate_routes']:
 for k in ['old_port_reroute','same_owner_shore_replacement','best_shortlisted_shore_replacement','direct_land_candidate']:
  v=e[k]
  if not v:continue
  if k=='direct_land_candidate':add('W108-'+e['route_id']+'-'+k,v['cells'],'land','W108')
  else:
   for part in ['from_access','sea','to_access']:add('W108-'+e['route_id']+'-'+k+'-'+part,v[part]['cells'],'sea' if part=='sea' else 'land','W108')
assert len([a for a in segments if a['group']!='W108'])==1717
existing_bad=[x['id'] for x in segments if x['medium_violations']];assert len(existing_bad)==22 and all(x.startswith('SEA-') for x in existing_bad)
# graph remains identical by replacing pilot paths only with same endpoints.
bad=set(existing_bad)
def comps(edges,nodes):
 a=defaultdict(set)
 for u,v in edges:a[u].add(v);a[v].add(u)
 seen=set();cs=[]
 for u in nodes:
  if u in seen:continue
  q=[u];seen.add(u)
  for x in q:
   for y in a[x]:
    if y not in seen:seen.add(y);q.append(y)
  cs.append(len(q))
 return sorted(cs,reverse=True)
def edg(x):return (x['from_hub'],x['to_hub'])
oldnodes=[x['hub_id'] for x in terms];allnodes=[x['hub_id'] for x in hubs]
roadedge=[edg(x) for x in road];survive=[edg(x) for x in sea if x['id'] not in bad]
addedsea=[edg(x) for x in w['candidate_routes'] if x['best_shortlisted_shore_replacement']]
addedland=[edg(x) for x in w['candidate_routes'] if x['direct_land_candidate']]
priority=[]
for x in load(s/'routes.json')['candidate_routes']:
 a=x['land_candidates']['any_border'];priority.append((x['hub_id'],a['target']))
graph={'old356_W106':comps(roadedge+survive,oldnodes),'old356_W108':comps(roadedge+survive+addedsea+addedland,oldnodes),'all397_with_W107':comps(roadedge+survive+addedsea+addedland+priority,allnodes)}
# Explicit pilot: every K3 remaining >12 road edge plus two high spill corridors and one high-grade/high-spill corridor.
pilot_ids=['ROAD-0059','ROAD-0160','ROAD-0203','ROAD-0201','ROAD-0283']
# If K4 exists include one worst novel threshold corridor, one worst local diagnostic spill corridor if distinct.
if 'K4' in Z:
 q=[x for x in segments if x['group']=='W85-road' and x['id'] not in pilot_ids]
 pilot_ids.append(max(q,key=lambda x:x['variants']['K4']['max_grade_pct'])['id'])
 if 'K4' in hydro:
  q=[x for x in q if x['id'] not in pilot_ids]
  pilot_ids.append(max(q,key=lambda x:x['variants']['K4']['max_diagnostic_spill_above_z_m'])['id'])
# Fixed horizontal route with endpoint-anchored mathematical altitude profile: optimize L1 absolute elevation deviation.
# Not structure feasibility. Geometry uses cell centers. >5m and >20m bins are screening only.
def deck(p,k,limit):
 p,d=spatial(p);g=Z[k][p].astype(float);n=len(p);cap=d*10*limit
 A=[];B=[]
 for i in range(n-1):
  A.extend([(i,i+1,1),(i+1,i,1)])
 # sparse rows: +h_i-h_j <= cap, -h_i+h_j <= cap; +/- (h_i-g_i)<= a_i.
 row=[];col=[];data=[];b=[]
 def cons(inds,vals,rhs):
  r=len(b);row.extend([r]*len(inds));col.extend(inds);data.extend(vals);b.append(rhs)
 for i,c in enumerate(cap):
  cons([i,i+1],[1,-1],c);cons([i,i+1],[-1,1],c)
 for i,zi in enumerate(g):
  cons([i,n+i],[1,-1],zi);cons([i,n+i],[-1,-1],-zi)
 bounds=[(None,None)]*n+[(0,None)]*n;bounds[0]=(g[0],g[0]);bounds[n-1]=(g[-1],g[-1])
 res=linprog(np.r_[np.zeros(n),np.ones(n)],A_ub=coo_matrix((data,(row,col)),shape=(len(b),2*n)).tocsr(),b_ub=b,bounds=bounds,method='highs')
 if not res.success:return {'grade_limit_pct':limit,'feasible_mathematical_profile':False,'solver_status':int(res.status),'message':res.message}
 h=res.x[:n];off=h-g;grade=abs(np.diff(h))/(10*d);assert grade.max(initial=0)<=limit+1e-7 and abs(h[0]-g[0])<1e-7 and abs(h[-1]-g[-1])<1e-7
 # Offset sign doesn't decide bridge, earthwork, tunnel, or deck; classify only kind of structural question.
 hq={'grade_limit_pct':limit,'feasible_mathematical_profile':True,'cell_center_deck_m':h.tolist(),'max_profile_grade_pct':float(grade.max(initial=0)),'max_positive_offset_m':float(max(0,off.max(initial=0))),'max_negative_offset_m':float(max(0,(-off).max(initial=0))),'nodes_positive_offset_gt5_gt20':[int((off>x).sum()) for x in (5,20)],'nodes_negative_offset_gt5_gt20':[int((off<-x).sum()) for x in (5,20)],'absolute_offset_sum_m_nodes':float(np.abs(off).sum())}
 if k in hydro:
  q=hydro[k];hq['profile_below_diagnostic_spill_cells']=int(((q['spill'][p]>h+1e-7)&(q['spill'][p]>g)).sum())
 return hq
# Crop within local 12,30 cells of exact old path (not arbitrary new national crossings). Candidate owner sequence restricted to set from old path.
def reroute(p,k,buffer,limit,water_aware):
 r,c=np.divmod(p,W)
 if c.max()-c.min()>W//2:return None # pilots don't wrap
 r0=max(0,r.min()-buffer);r1=min(H,r.max()+buffer+1);c0=max(0,c.min()-buffer);c1=min(W,c.max()+buffer+1);ww=c1-c0
 ids=np.arange((r1-r0)*ww).reshape(r1-r0,ww);glob=(np.arange(r0,r1)[:,None]*W+np.arange(c0,c1)[None,:]).ravel();keep=np.ones(ids.shape,bool);keep[r-r0,c-c0]=False
 region=(distance_transform_edt(keep)<=buffer)&L[glob].reshape(ids.shape)&np.isin(T[glob],np.unique(T[p])).reshape(ids.shape)
 a,b=ids[:,:-1],ids[:,1:];ok=region[:,:-1]&region[:,1:]
 c,d=ids[:-1,:],ids[1:,:];ok2=region[:-1,:]&region[1:,:]
 u=np.r_[a[ok],c[ok2]];v=np.r_[b[ok],d[ok2]];gu,gv=glob[u],glob[v];dist=km(gu,gv)
 zz=Z[k].astype(float);grade=abs(zz[gu]-zz[gv])/(10*dist);mask=np.ones(len(u),bool) if limit is None else grade<=limit
 cost=dist*(1+0.4*(grade/6)**2) if limit is None else dist.copy()
 if water_aware:
  if k not in hydro:return None
  q=hydro[k];wet=(q['spill']>Z[k]);river=q['acc']>=1000;cost=cost*(1+1.5*(wet[gu]|wet[gv])+0.75*(river[gu]|river[gv]))
 u,v,cost=u[mask],v[mask],cost[mask]
 mat=coo_matrix((np.r_[cost,cost],(np.r_[u,v],np.r_[v,u])),shape=(len(glob),len(glob))).tocsr()
 def loc(x):rr,cc=divmod(int(x),W);return (rr-r0)*ww+cc-c0
 s,e=loc(p[0]),loc(p[-1]);ds,pr=dijkstra(mat,indices=s,return_predecessors=True)
 if not np.isfinite(ds[e]):return None
 path=[e]
 while path[-1]!=s:path.append(int(pr[path[-1]]));assert path[-1]>=0 and len(path)<=len(glob)
 path=glob[path[::-1]];assert path[0]==p[0] and path[-1]==p[-1] and L[path].all() and set(T[path])<=set(T[p])
 a=stat(path,'land');a.update(path_cells=path.tolist(),buffer_cells=buffer,grade_limit_pct=limit,water_penalty_diagnostic=water_aware,optimization_cost=float(ds[e]),old_route_distance_km=round(float(km(p[:-1],p[1:]).sum()),6),newly_used_candidate_owner_codes=sorted(set(map(int,T[path]))-set(map(int,T[p]))),old_border_transition_count=int((np.diff(T[p])!=0).sum()),new_border_transition_count=int((np.diff(T[path])!=0).sum()))
 return a
pilots=[]
for rid in pilot_ids:
 p=fixed[rid];e=next(x for x in road if x['id']==rid);q={'route_id':rid,'from_hub':e['from_hub'],'to_hub':e['to_hub'],'original_path_cells':p.tolist(),'original_path_stats':stat(p,'land'),'comparisons':{}}
 for k in [x for x in ('K3','K4') if x in Z]:
  comp={'fixed_deck_6pct':deck(p,k,6),'fixed_deck_12pct':deck(p,k,12),'reroutes':{}}
  for th in (6,12,None):
   for wet in (False,True):
    r=reroute(p,k,12,th,wet)
    if r is None:r=reroute(p,k,30,th,wet)
    if r and th is None:r['profile_6pct']=deck(np.array(r['path_cells']),k,6)
    comp['reroutes'][f'{th}_water{int(wet)}']=r
  q['comparisons'][k]=comp
 pilots.append(q);print('pilot',rid,flush=True)
summary={}
for group in sorted({a['group'] for a in segments})+['ALL','OLD1717']:
 q=[a for a in segments if a['group']==group or group=='ALL' or group=='OLD1717' and a['group']!='W108']
 land=[a for a in q if a['medium']=='land'];summary[group]={'segments':len(q),'land_segments':len(land),'sea_segments':len(q)-len(land),'cell_visits':sum(a['cells'] for a in q),'medium_violations':sum(a['medium_violations'] for a in q),'variants':{k:{'land_grade_over_counts':[sum(a['variants'][k]['over_2p5_3_6_12'][i] for a in land) for i in range(4)],'land_segments_with_max_over6':sum(a['variants'][k]['max_grade_pct']>6 for a in land),'maximum_land_grade_pct':max([a['variants'][k]['max_grade_pct'] for a in land] or [0]),'land_spill_positive_cell_visits':sum(a['variants'][k].get('spill_positive_cells',0) for a in land) if k in hydro else None} for k in Z}}
refixed={'fixed_source_commit':'1f41522cd655fe2411739fa39ed259032820caca','source_hashes':{str(p):sha(p) for p in [s/'road-corridors.json',s/'sea-corridors.json',s/'transport-terminals.json',s/'hubs.json',s/'routes.json',inputs/'routes-all22.json',inputs/'territorial-allocation-candidate.npz',inputs/'air-link-candidates.json',inputs/'rail-corridor-candidates.json']},'elevation_hashes':{k:hashlib.sha256(z.tobytes()).hexdigest() for k,z in Z.items()},'hub_count':len(hubs),'hubs_height_diff_from_D':{k:int((z[hidx]!=Z['D'][hidx]).sum()) for k,z in Z.items()},'unchanged_land_ocean_and_territorial_grid':True,'existing_bad_old_sea_ids':existing_bad,'graph':graph,'summary':summary,'network_checks_media_adjacency_including_pilots':checks,'pilot_ids':pilot_ids,'limits':'Native terrain slope and hypothetical profile not real road engineering. Diagnostic spill is not actual flood stage. Path graph not service capacity or rights.'}
(out/'network-review.json').write_text(json.dumps(refixed,ensure_ascii=False,indent=2))
(out/'pilots.json').write_text(json.dumps(pilots,ensure_ascii=False,indent=2))
(out/'all-fixed-segments.json').write_text(json.dumps(segments,ensure_ascii=False,separators=(',',':')))
print(json.dumps(refixed['summary']['OLD1717'],indent=2))
