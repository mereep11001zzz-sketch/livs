import numpy as np, json, pathlib, hashlib, heapq, csv
P=pathlib.Path('../w121-recovered');H,W=1500,3000;N=H*W;R=1250.
K=np.fromfile(P/'terrain-base/K5-z.bin','i2');HS=np.fromfile(P/'terrain-base/Hstrict-z.bin','i2');L=np.fromfile(P/'terrain-base/D-land.bin','u1').astype(bool)
O=np.load(P/'ecology-source/territorial-allocation-candidate.npz')['territorial_index_candidate'].ravel();C=np.load(P/'population/catchment-maps.npz')['new_hub_index'].ravel();p=np.load(P/'population/population-candidate.npz');U=p['urban_population'].ravel();T=p['rural_population'].ravel()
hubs=json.load(open(P/'routes-source/hubs.json'));sites={x['hub_id']:x for x in json.load(open('../w121-sites/site-candidate-ledger.json'))}
sha=lambda a:hashlib.sha256(a.tobytes()).hexdigest();fh=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
assert sha(K)=='238cb9e2882a2feaa06c53fcf885c29c79fdea224fc66924c4414d3dc3fd6cc0' and sha(HS)=='64e08bc5b05b51e262c385ea3af12655a89b7a9f75535d4640cfc85a810bbf0b'
assert U.sum()==350000000 and T.sum()==150000000 and len(hubs)==397
ids=[x['cell_id'] for x in hubs];assert len(set(ids))==397 and np.all(L[ids]) and np.array_equal(C[ids],np.array([x['map_index'] for x in hubs]))
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);hor=2*R*np.arcsin(np.cos(lat)*np.sin(np.pi/W));vert=R*np.abs(np.diff(lat))
def xyz(id):
 r,c=np.divmod(id,W);a=(c+.5)*2*np.pi/W-np.pi;b=lat[r];return np.stack([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)],axis=-1)
def dist(a,b):return 2*R*np.arcsin(np.minimum(1,np.linalg.norm(xyz(a)-xyz(b),axis=-1)/2))
# bounded shortest path length on occupied/unoccupied same-owner, same frozen catchment native land.
# A grade limit is a screening proxy, not a built road or pedestrian network.
def walk(Z,source,owner,catch,grade,limit=40.):
 assert L[source] and O[source]==owner and C[source]==catch
 ds={source:0.};q=[(0.,int(source))]
 while q:
  d,i=heapq.heappop(q)
  if d!=ds[i]:continue
  r,c=divmod(i,W)
  ns=[(r*W+(c+1)%W,hor[r]),(r*W+(c-1)%W,hor[r])]
  if r+1<H:ns.append((i+W,vert[r]))
  if r>0:ns.append((i-W,vert[r-1]))
  for j,l in ns:
   if not L[j] or O[j]!=owner or C[j]!=catch or abs(int(Z[i])-int(Z[j]))>grade*l*10+1e-8:continue
   d2=d+l
   if d2<=limit and d2<ds.get(j,np.inf):ds[j]=float(d2);heapq.heappush(q,(float(d2),int(j)))
 return ds
def count(ds,b):
 a=np.array([i for i,d in ds.items() if d<=b],dtype='i4');return {'cells':len(a),'urban':int(U[a].sum()),'rural':int(T[a].sum())}
def cover(ds):return {str(b):count(ds,b) for b in [10,20,40]}
def union(a,b):
 c=a.copy()
 for i,d in b.items():c[i]=min(d,c.get(i,np.inf))
 return c
# exact map grouping, no population movement. Restrict same owner in case historical catchment crosses adjusted boundaries.
by={}
for h in hubs:
 i=h['cell_id'];idx=h['map_index'];owner=int(O[i]);by[idx]=np.flatnonzero((C==idx)&(O==owner)&L).astype('i4')
rows=[];broad={n:{str(g):{str(b):{'urban':0,'rural':0,'cells':0} for b in [10,20,40]} for g in [6,12]} for n in ['K5','Hstrict']}
for h in hubs:
 hid=h['hub_id'];i=h['cell_id'];idx=h['map_index'];owner=int(O[i]);popids=by[idx];s=sites.get(hid);cand=s.get('preferred_min_radius_candidate') if s else None;j=int(cand['center']['cell_id']) if cand else None
 if j is not None:assert L[j] and O[j]==owner and C[j]==idx and j!=i and U[j]>0
 reference_mask=dist(i,popids)<=40
 if j is not None:reference_mask|=dist(j,popids)<=40
 ref=popids[reference_mask];refU=int(U[ref].sum());refR=int(T[ref].sum())
 row={'hub_id':hid,'country_id':h['country_id'],'old_cell_id':i,'candidate_cell_id':j,'map_index':idx,'owner_index':owner,'focus':s is not None,'occupied_old_cell':int(U[i]),'occupied_candidate_cell':int(U[j]) if j is not None else None,'catchment_urban_same_owner_land':int(U[popids].sum()),'catchment_rural_same_owner_land':int(T[popids].sum()),'local_reference_urban_union40km':refU,'local_reference_rural_union40km':refR,'history_status':'unknown; no historic center type asserted','coverage':{}}
 for n,Z in [('K5',K),('Hstrict',HS)]:
  row['coverage'][n]={}
  for g in [6,12]:
   a=walk(Z,i,owner,idx,g);single=cover(a);d={'old_single':single}
   for b in [10,20,40]:
    for t in ['urban','rural','cells']:broad[n][str(g)][str(b)][t]+=single[str(b)][t]
   if j is not None:
    b=walk(Z,j,owner,idx,g);du=union(a,b);d['candidate_single']=cover(b);d['dual']=cover(du)
    d['dual_increment_best_single']={str(k):{t:d['dual'][str(k)][t]-max(d['old_single'][str(k)][t],d['candidate_single'][str(k)][t]) for t in ['urban','rural','cells']} for k in [10,20,40]}
    assert all(v>=0 for k in d['dual_increment_best_single'].values() for v in k.values())
   row['coverage'][n][str(g)]=d
 if j is not None:
  # transparent decision proxy, not an adopted city classification. K5 and Hstrict separately.
  # Require ≥1000 urban residents AND ≥5% of the identical union40km reference at 20km; confirm across grade limits.
  conditions={}
  for n in ['K5','Hstrict']:
   rec=row['coverage'][n];inc=[rec[str(g)]['dual_increment_best_single']['20']['urban'] for g in [6,12]]
   sens={str(p):[x>=1000 and x>=p/100*refU for x in inc] for p in [2,5,10]}
   old=rec['6']['old_single']['20']['urban'];new=rec['6']['candidate_single']['20']['urban']
   status='strong_dual_service_candidate' if all(sens['5']) else 'conditional_dual_service_candidate' if any(sens['5']) else 'single_or_unresolved_no_material_dual_gain'
   conditions[n]={'status':status,'dual_increment_urban_20km_grade6_12':inc,'sensitivity_pct_2_5_10':sens,'candidate_minus_old_urban_20km_grade6':new-old,'old_20km_grade6_reference_share':old/max(refU,1)}
  row['dual_service_classification']=conditions
  # Fully matched K5/Hstrict corroboration; preserve inhabited old center even in candidate-only experiment.
  kk=conditions['K5']['status'];hh=conditions['Hstrict']['status']
  row['recommendation_status']='dual_geometry_support_both_terrains' if kk==hh=='strong_dual_service_candidate' else 'conditional_compare_history_facilities' if 'strong_dual' in kk or 'strong_dual' in hh or 'conditional_dual' in kk or 'conditional_dual' in hh else 'retain_old_center_default_or_unresolved'
 else:row['recommendation_status']='retain_old_center_only_candidate_unavailable' if s else 'baseline_single_test_only_no_alternative_search'
 rows.append(row)
# verify no overlap between catchments; catchment grouping assignment unchanged and all populations retain exact source totals.
assigned=np.concatenate(list(by.values()));assert len(assigned)==len(np.unique(assigned))
for n in broad:
 for g in broad[n]:
  for b in broad[n][g]:assert broad[n][g][b]['urban']<=U.sum() and broad[n][g][b]['rural']<=T.sum()
focus=[r for r in rows if r['focus']];dual=[r for r in rows if r['candidate_cell_id'] is not None]
summary={'status':'candidate geometry service comparison, not travel-time or actual facility capacity, no adoption','hubs_total':397,'focus_count':len(focus),'dual_test_count':len(dual),'no_alternative_focus_count':sum(r['candidate_cell_id'] is None for r in focus),'pop_original_totals':[int(U.sum()),int(T.sum())],'same_owner_assigned_land_totals':[int(U[assigned].sum()),int(T[assigned].sum())],'no_reassignment':True,'broad_old_center_population_coverage':broad,'classification_count':{k:sum(r['recommendation_status']==k for r in rows) for k in sorted(set(r['recommendation_status'] for r in rows))},'focus50_matched_aggregate':{},'input_hashes':{'K5':sha(K),'Hstrict':sha(HS),'L':sha(L),'owner':sha(O),'catchment':sha(C),'U':sha(U),'rural':sha(T),'hubs':fh(P/'routes-source/hubs.json'),'site_ledger':fh('../w121-sites/site-candidate-ledger.json')}}
for n in ['K5','Hstrict']:
 summary['focus50_matched_aggregate'][n]={}
 for g in ['6','12']:
  summary['focus50_matched_aggregate'][n][g]={}
  for b in ['10','20','40']:
   summary['focus50_matched_aggregate'][n][g][b]={m:{t:sum(r['coverage'][n][g][m][b][t] for r in dual) for t in ['urban','rural','cells']} for m in ['old_single','candidate_single','dual']}
pathlib.Path('urban-center-ledger.json').write_text(json.dumps(rows,indent=2));pathlib.Path('urban-center-summary.json').write_text(json.dumps(summary,indent=2))
with open('urban-center-comparison.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['hub_id','country_id','old_cell','candidate_cell','focus','history_status','class','terrain','grade_cap_percent','radius_km','old_urban','candidate_urban','dual_urban','dual_added_best_single_urban','old_rural','candidate_rural','dual_rural','local_reference_urban_union40km'])
 for r in rows:
  for n in ['K5','Hstrict']:
   for g in ['6','12']:
    d=r['coverage'][n][g]
    for b in ['10','20','40']:
     w.writerow([r['hub_id'],r['country_id'],r['old_cell_id'],r['candidate_cell_id'],r['focus'],r['history_status'],r['recommendation_status'],n,g,b,d['old_single'][b]['urban'],d.get('candidate_single',{}).get(b,{}).get('urban'),d.get('dual',{}).get(b,{}).get('urban'),d.get('dual_increment_best_single',{}).get(b,{}).get('urban'),d['old_single'][b]['rural'],d.get('candidate_single',{}).get(b,{}).get('rural'),d.get('dual',{}).get(b,{}).get('rural'),r['local_reference_urban_union40km']])
print(json.dumps(summary,indent=2))
