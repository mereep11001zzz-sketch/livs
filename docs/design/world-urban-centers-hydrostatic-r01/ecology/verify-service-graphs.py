"""Independent scipy sparse-shortest-path replay of W122 terrain's priority queue. No physical service/road travel assertion."""
import pathlib,json,hashlib,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.ndimage import maximum_filter
B=pathlib.Path('w121-recovered');O=pathlib.Path('w122-center-ecology');P=B/'terrain-base';H,W=1500,3000;N=H*W
L=np.fromfile(P/'D-land.bin','u1').astype(bool);T=np.load(B/'ecology-source/territorial-allocation-candidate.npz')['territorial_index_candidate'].ravel();C=np.load(B/'population/catchment-maps.npz')['new_hub_index'].ravel();p=np.load(B/'population/population-candidate.npz');U=p['urban_population'].ravel();R=p['rural_population'].ravel();h=json.load(open(B/'routes-source/hubs.json'));m=json.load(open('w121-sites/selected-site-mapping.json'));sel={x['hub_id']:x['site_cell_id'] for x in m};alts={x['hub_id']:x['first_alternate']['cell_id'] for x in json.load(open('w121-ecology/pool-replay.json'))['separate_water_proxy_sensitivity']}
Z={n:np.fromfile(P/f'{n}-z.bin','i2') for n in ['K5','Hstrict']};hydro={n:{k:np.fromfile(P/f'{n}-{k}.bin','i4') for k in ['acc','spill']} for n in Z}
for n in Z:hydro[n]['near']=maximum_filter(hydro[n]['acc'].reshape(H,W),size=7,mode=('nearest','wrap')).ravel();hydro[n]['positive']=hydro[n]['spill']>Z[n]
ref=json.load(open('w122-urban-centers/urban-center-ledger.json'));ref={x['hub_id']:x for x in ref};assert len(ref)==397
def km(a,b):
 rr,cc=np.divmod(a,W);r,c=np.divmod(b,W);phi=np.arcsin(1-2*(rr+.5)/H);q=np.arcsin(1-2*(r+.5)/H)
 return 2500*np.arcsin(np.sqrt(np.clip(np.sin((phi-q)/2)**2+np.cos(phi)*np.cos(q)*np.sin((cc-c)*np.pi/W)**2,0,1)))
def population(ids):
 return {'cells':len(ids),'urban':int(U[ids].sum()),'rural':int(R[ids].sum())}
def hydro_contacts(ids,n):
 d=hydro[n];sp=d['positive'][ids];near=d['near'][ids]>=1000
 return {'positive_diagnostic_spill_cells':int(sp.sum()),'positive_diagnostic_spill_urban':int(U[ids[sp]].sum()),'positive_diagnostic_spill_rural':int(R[ids[sp]].sum()),'near_major_accum_cells':int(near.sum()),'near_major_accum_urban':int(U[ids[near]].sum()),'near_major_accum_rural':int(R[ids[near]].sum())}
def graph(z,ids,grade,centers):
 # Build undirected east/south edges exactly once; independent geodesic distance and scipy sparse dijkstra.
 rr,cc=np.divmod(ids,W);a=[];b=[];ds=[]
 for dr,dc in [(0,1),(1,0)]:
  y=rr+dr;x=(cc+dc)%W;nei=y*W+x;ix=np.searchsorted(ids,nei);ok=(y<H)&(ix<len(ids));i=np.flatnonzero(ok);j=ix[i];match=ids[j]==nei[i];i=i[match];j=j[match]
  dd=km(ids[i],ids[j]);allowed=abs(z[ids[i]].astype('i4')-z[ids[j]])<=grade*dd*10+1e-8;a.extend(i[allowed]);b.extend(j[allowed]);ds.extend(dd[allowed])
 shape=(len(ids),len(ids));G=coo_matrix((np.array(ds), (np.array(a,dtype='i4'),np.array(b,dtype='i4'))),shape=shape).tocsr()
 ix=np.searchsorted(ids,centers);assert np.array_equal(ids[ix],centers)
 return dijkstra(G,directed=False,indices=ix,limit=40.00000001)
# Same-owner catchments disjoint; independently verify old/dual source IDs, and compare raw coverage exactly.
by=np.argsort(C,kind='stable');edges=np.searchsorted(C[by],np.arange(399));records=[];compare=0;tolcases=[]
for q in h:
 hid=q['hub_id'];i=q['cell_id'];idx=q['map_index'];old=ref[hid];j=sel.get(hid);alt=alts.get(hid)
 ids0=by[edges[idx]:edges[idx+1]];ids0=np.sort(ids0[L[ids0]&(T[ids0]==T[i])])
 assert old['old_cell_id']==i and old['candidate_cell_id']==j and idx==old['map_index']
 assert old['catchment_urban_same_owner_land']==U[ids0].sum() and old['catchment_rural_same_owner_land']==R[ids0].sum()
 centers=np.array([i]+([j] if j is not None else [])+([alt] if alt is not None else []))
 dref=km(i,ids0)<=40
 if j is not None:dref|=km(j,ids0)<=40
 assert old['local_reference_urban_union40km']==U[ids0[dref]].sum() and old['local_reference_rural_union40km']==R[ids0[dref]].sum()
 # Valid any path of length <=40 cannot have any node farther than40 geodesic from its start.
 region=np.zeros(len(ids0),bool)
 for q0 in centers:region|=km(q0,ids0)<=40+1e-8
 ids=ids0[region];assert len(ids)>0
 row={'hub_id':hid,'old_cell_id':i,'service_cell_id':j,'alt_cell_id':alt,'reference_urban':int(U[ids0[dref]].sum()),'reference_rural':int(R[ids0[dref]].sum()),'coverage':{}}
 for n,z in Z.items():
  row['coverage'][n]={}
  for g in [6,12]:
   distances=graph(z,ids,g,centers);a=distances[0]
   roles={'old_single':a}
   if j is not None:roles.update(candidate_single=distances[1],dual=np.minimum(a,distances[1]))
   if alt is not None:roles.update(alt_single=distances[2],old_alt_dual=np.minimum(a,distances[2]))
   v={}
   for role,d in roles.items():
    v[role]={}
    for r in [10,20,40]:
     mask=(d<=r);cells=ids[mask];pop=population(cells)
     if role in old['coverage'][n][str(g)]:
      actual=old['coverage'][n][str(g)][role][str(r)]
      if actual!=pop:
       # Bound ties can differ at machine precision; verify exact lower/upper coverage around limit and record. No relaxed adoption thresholds.
       low=population(ids[d<=r-1e-8]);high=population(ids[d<=r+1e-8]);assert all(low[k]<=actual[k]<=high[k] for k in actual),(hid,n,g,role,r,actual,pop)
       tolcases.append({'hub_id':hid,'terrain':n,'grade':g,'role':role,'radius':r,'reference':actual,'independent':pop,'low':low,'high':high})
      compare+=1
     q1=pop
     if hid in sel:q1={**pop,'D8_contacted_population':hydro_contacts(cells,n)}
     v[role][str(r)]=q1
   if j is not None:
    for r in [10,20,40]:
     aa=population(ids[a<=r]);bb=population(ids[distances[1]<=r]);dual=population(ids[np.minimum(a,distances[1])<=r]);inter=population(ids[(a<=r)&(distances[1]<=r)]);assert all(aa[k]+bb[k]-inter[k]==dual[k] for k in aa)
     v.setdefault('same_people_overlap',{})[str(r)]=inter
   row['coverage'][n][str(g)]=v
 records.append(row)
# independent coverage classifications on all50 matched, compare original status unless exact boundary tie.
for row in records:
 if row['service_cell_id'] is None:continue
 refU=row['reference_urban'];old=ref[row['hub_id']]
 for n in Z:
  v=row['coverage'][n];inc=[v[str(g)]['dual']['20']['urban']-max(v[str(g)]['old_single']['20']['urban'],v[str(g)]['candidate_single']['20']['urban']) for g in [6,12]]
  assert inc==old['dual_service_classification'][n]['dual_increment_urban_20km_grade6_12'],(row['hub_id'],n,inc)
summary={}
for n in Z:
 summary[n]={}
 for g in ['6','12']:
  summary[n][g]={}
  for r0 in ['10','20','40']:
   matched=[q['coverage'][n][g] for q in records if q['service_cell_id'] is not None]
   summary[n][g][r0]={role:{'urban':sum(a[role][r0]['urban'] for a in matched),'rural':sum(a[role][r0]['rural'] for a in matched),'same_people_overlap_urban':sum(a['same_people_overlap'][r0]['urban'] for a in matched),'D8_positive_spill_urban':sum(a[role][r0]['D8_contacted_population']['positive_diagnostic_spill_urban'] for a in matched),'D8_near_major_urban':sum(a[role][r0]['D8_contacted_population']['near_major_accum_urban'] for a in matched)} for role in ['old_single','candidate_single','dual']}
   six=[q['coverage'][n][g] for q in records if q['alt_cell_id'] is not None]
   summary[n][g][r0]['six_service_dual_comparison']={role:{'urban':sum(a[role][r0]['urban'] for a in six),'rural':sum(a[role][r0]['rural'] for a in six),'D8_positive_spill_urban':sum(a[role][r0]['D8_contacted_population']['positive_diagnostic_spill_urban'] for a in six),'D8_near_major_urban':sum(a[role][r0]['D8_contacted_population']['near_major_accum_urban'] for a in six)} for role in ['dual','old_alt_dual']}
output={'verified_all_397_old_hubs':True,'matched_50_dual':True,'independent_coverage_table_checks':compare,'floating_radius_boundary_tolerance_cases':tolcases,'all_50_dual_classifications_exact':True,'coverage_is_union_not_reassignment':True,'global_population_still_350m_150m':[int(U.sum()),int(R.sum())],'summary':summary,'six_and_focus_coverage_with_D8_contacts':[r for r in records if r['hub_id'] in sel],'limits':'Shortest graph distance under coarse grade, not actual roads/times, facility capacity, actual flooding, available water, or travel rights. D8 contacted population is assigned resident count in cells with geometric flag, not population harmed or at risk.'}
(O/'service-coverage-independent.json').write_text(json.dumps(output,indent=2)+'\n')
print('checks',compare,'radius ties',len(tolcases));print(json.dumps({n:{g:summary[n][g]['20'] for g in ['6','12']} for n in Z},indent=2))
