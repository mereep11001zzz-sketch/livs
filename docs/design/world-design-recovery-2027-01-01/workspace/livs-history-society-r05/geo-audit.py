from pathlib import Path
import csv,json,hashlib,math,collections
import numpy as np
from scipy.ndimage import label
from scipy.spatial import cKDTree
P=Path(__file__).resolve().parent;R=P.parent;S=P/'geo-source'
def rd(p,sep='\t'):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter=sep))
def put(p,rs):
 with p.open('w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
def gh(p):
 b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
expected={'territory.npz':'63bdacfc922c8874a2b66611db42a8afd76ea74c','combined-land-topology.npz':'ef828233cd73d68db5ed27f465794916b8a30cb1','hstrict-patch.npz':'1c06f15803ae8114d6d689228a180cdfc96a20c9','namespace.json':'6587d21bda3153c55e9de9a631e90ffbffe6c78e','ledger-readme.md':'89baec8b6c1588ff6238aaa9114a1fbf873c7191','overview.json':'822da9d91e06a176ddeb38c7d1d1657546421c6a','zones.json':'46e5b7f7ddc6f0c021493f6d25263f7ba117145e','stable-country-ids.csv':'6b982dd413081890555fd306aa1c73061da5beaa','added-components.csv':'5203aa0e834a142f504575d91a4ff1c67ba8bfa0'}
assert all(gh(S/k)==v for k,v in expected.items())
f=np.load(S/'territory.npz');g=np.load(S/'combined-land-topology.npz');A=f['territorial_index_candidate'];land=f['physical_land_candidate'];status=f['allocation_status'];ny,nx=land.shape
assert (ny,nx)==(1500,3000) and int(land.sum())==1664541 and np.array_equal(land,g['landmask'])
assert np.all(A[~land]==0)
# 4-neighbour land/water connected components, longitude wrap; no artificial bridge at the poles.
def wrap_labels(mask):
 a,n=label(mask);parent=np.arange(n+1,dtype=np.int32)
 def root(i):
  while i!=parent[i]:parent[i]=parent[parent[i]];i=parent[i]
  return int(i)
 for l,r in zip(a[:,0],a[:,-1]):
  if l and r:
   l,r=root(l),root(r)
   if l!=r:parent[max(l,r)]=min(l,r)
 for i in range(1,n+1):parent[i]=root(i)
 out=parent[a]
 # stable component ID = minimum cell ID + 1, 0 reserved
 mn=np.full(n+1,ny*nx+1,np.int64);np.minimum.at(mn,out.ravel(),np.arange(ny*nx,dtype=np.int64)+1);mn[0]=0
 return mn[out]
L=wrap_labels(land);O=wrap_labels(~land);cnt=collections.Counter(L[land].ravel());wc=collections.Counter(O[~land].ravel());oceanid=wc.most_common(1)[0][0];ocean=O==oceanid
assert np.array_equal(ocean,g['largest_ocean_4near'])
def nb(a):
 # vertical no wrapping; horizontal yes; outside polar bounds false
 return a | np.roll(a,1,axis=1) | np.roll(a,-1,axis=1) | np.vstack((np.zeros((1,nx),bool),a[:-1])) | np.vstack((a[1:],np.zeros((1,nx),bool)))
# nb includes self, harmless because opposite mask in all contact checks.
shore=land&nb(ocean);wateredge=land&nb(~land);oceanborder=ocean&nb(land)
# W105 hub projections prove equal-area lat mapping, not linear-lat raster.
def ij(lon,lat):
 return min(ny-1,max(0,int((1-math.sin(math.radians(lat)))*ny/2))),int((lon+180)%360*nx/360)%nx
def xyz(ids):
 y,x=np.divmod(np.asarray(ids,dtype=np.int64),nx);s=1-2*(y+.5)/ny;lon=np.radians(-180+(x+.5)*360/nx);c=np.sqrt(np.maximum(0,1-s*s));return np.stack((c*np.cos(lon),c*np.sin(lon),s),axis=-1)
hub=rd(R/'livs-pre2-world-reference-r01/source/hub.csv',',');checks=0
for r in hub:
 if not r['W105_cell_id'] or not r['latitude']:continue
 i,j=ij(float(r['longitude']),float(r['latitude']));assert i*nx+j==int(r['W105_cell_id']),(r['hub_id'],i,j,r['W105_cell_id']);checks+=1
anchors=json.loads((S/'overview.json').read_text())['continents'];mains=collections.defaultdict(list)
for name,lon,lat,_ in anchors:
 i,j=ij(lon,lat);component=int(L[i,j]);assert component!=0; mains[component].append(name)
assert len(mains)==6 and any(v==['C1','C2'] for v in mains.values())
mainlabel={k:'+'.join(v) for k,v in mains.items()};mainmask=np.isin(L,list(mains))
# coastline boundary trees are sufficient for min distance from land on another component.
mainshore={k:np.flatnonzero((L==k)&wateredge) for k in mains}
mt={k:cKDTree(xyz(v)) for k,v in mainshore.items()};ostree=cKDTree(xyz(np.flatnonzero(oceanborder)))
def km(chord):return 2500*math.asin(min(1,float(chord)/2))
def closest(tree,cells):
 d,_=tree.query(xyz(cells),k=1);return km(d.min())
soc={r['country_id']:r for r in rd(R/'livs-history-society-r04/all-177-index.tsv')}
country={r['country_id']:r for r in rd(R/'livs-pre2-world-reference-r01/source/country.csv',',')}
content={r['country_id']:r for r in rd(R/'livs-pre2-world-reference-r01/source/content-country.csv',',')}
conditions={r['country_id']:r for r in rd(R/'livs-country-specific-r01/source/conditions.csv',',')}
doss={r['country_id']:r for p in sorted((R/'livs-history-society-r01').glob('country-dossier-*.jsonl')) for r in [json.loads(l) for l in p.read_text().splitlines()]}
assert len(soc)==len(country)==len(content)==len(conditions)==len(doss)==177
rows=[];assert set(soc)==set(country)==set(content)==set(conditions)==set(doss)
for cid,c in country.items():
 n=int(c['stable_grid_index']);cy=soc[cid];model=content[cid];d=doss[cid];m=A==n;assert m.sum()==int(c['w108_land_cells_candidate']) and np.all(land[m])
 ids=np.flatnonzero(m);counts=collections.Counter(L[m])
 iy,ix=np.divmod(ids,nx);y0,y1=int(iy.min()),int(iy.max())+1;x0,x1=int(ix.min()),int(ix.max())+1
 local,n_local=label(m[y0:y1,x0:x1])
 if x0==0 and x1==nx:
  parent=list(range(n_local+1))
  def find(i):
   while i!=parent[i]:i=parent[i]
   return i
  for a,b in zip(local[:,0],local[:,-1]):
   if a and b:
    a,b=find(int(a)),find(int(b))
    if a!=b:parent[max(a,b)]=min(a,b)
  own_n=len({find(i) for i in range(1,n_local+1)})
 else:own_n=n_local
 joined=[k for k in counts if k in mains];onmain=sum(counts[k] for k in joined);islands=len(ids)-onmain
 shores=int(np.sum(m&shore));waters=int(np.sum(m&wateredge))
 # country border cells are sufficient for distance to exterior point, use all for small countries (bounded).
 border=m & nb(~m);bids=np.flatnonzero(border);assert len(bids)>0
 nearest={mainlabel[k]:0.0 if k in joined else round(closest(mt[k],bids),3) for k in mains}
 near=min(nearest,key=nearest.get)
 ocd=round(closest(ostree,bids),3)
 if cid in ('P141','P142'):display='地理参照なし（補完地形）'
 else:display=model['real_geography_model']
 assert model['LIVS_country']==cy['name'] and cy['name']==c['name_ja_candidate']
 centroid=xyz(ids).mean(axis=0);centroid/=np.linalg.norm(centroid);lat=math.degrees(math.asin(float(centroid[2])));lon=math.degrees(math.atan2(float(centroid[1]),float(centroid[0])))
 conlabel='島嶼のみ' if not joined else '本体と島嶼' if islands else '大陸陸塊上'
 rows.append(dict(country_id=cid,LIVS_name=cy['name'],real_geography_reference=display,W103_codes=model['real_codes_W103'],W108_codes=model['real_codes_W108'],stable_grid_index=n,original_continent_label=cy['continent'],forum_candidate=d['geographic_forum_candidate'],history_draft_status=cy['current_history_status'],country_cells=int(m.sum()),country_own_components_4wrap=own_n,physical_land_components=len(counts),component_min_cell_ids_plus1=';'.join(f'{k}:{v}' for k,v in counts.most_common()),mainland_components=';'.join(mainlabel[k] for k in joined),cells_on_mainland=onmain,cells_on_islands=islands,physical_class=conlabel,nearest_mainland_candidate=near,nearest_mainland_km=nearest[near],nearest_all_mainlands_km=json.dumps(nearest,ensure_ascii=False),open_ocean_contact_cells_4=shores,any_water_contact_cells_4=waters,Hstrict_prior_coastal_cells=conditions[cid]['Hstrict_coastal_cells'],min_land_to_open_ocean_cell_center_km=ocd,centroid_lon_deg=round(lon,5),centroid_lat_deg=round(lat,5),actual_port_or_route_verified=False,political_affiliation_changed=False,status='W108_candidate_raster_geometric_only'))
put(P/'geo-177-crosswalk.tsv',rows)
pending=[r for r in rows if r['original_continent_label']=='未確定'];assert len(pending)==32
put(P/'geo-32-unresolved.tsv',pending)
# RF02 is forum, not continent. IDs exactly identify discrepancy.
rf2={r['country_id'] for r in rows if r['forum_candidate']=='RF02'};c2={r['country_id'] for r in rows if r['original_continent_label'] in ('C2','C2島嶼')};assert rf2-c2=={'P111','P112','P126'} and not c2-rf2
# W108 detached special labels retain PAN etc independently; no transfer from reference matching.
det=json.loads((S/'namespace.json').read_text())['W108_active_detached_preserved']
for r in det:assert int((A==r['W108_current_detached_numeric_code']).sum())==r['cells']
assert sum(r['cells'] for r in det)==697
# compare all four previous coastline conflicts; no actual harbor inferred.
coast=[r for r in rows if r['country_id'] in ('N13','P069','N16','P046','P147','P023','P141','P142')]
put(P/'geo-matched-coast-controls.tsv',coast)
report={'grid_shape':[ny,nx],'world_radius_km':1250,'equal_area_cell_km2':4*math.pi*1250**2/(ny*nx),'land_cells':int(land.sum()),'land_components_4wrap':len(cnt),'water_components_4wrap':len(wc),'largest_ocean_cells':int(ocean.sum()),'mainland_component_anchors':{str(k):{'labels':v,'cells':int(cnt[k])} for k,v in mains.items()},'W105_hub_coordinate_checks':checks,'all_177_counts_exact':True,'unresolved_physical_class_counts':dict(collections.Counter(r['physical_class'] for r in pending)),'RF02_count':len(rf2),'C2_label_count':len(c2),'forum_only_ids':sorted(rf2-c2),'retained_pending_cells':697,'geography_reference_missing_explicit':['P141','P142'],'port_or_political_affiliation_adopted':False,'source_blobs':expected}
(P/'geo-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False,indent=2))
