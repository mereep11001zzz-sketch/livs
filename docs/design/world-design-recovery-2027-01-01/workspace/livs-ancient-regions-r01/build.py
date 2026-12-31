import numpy as np,json,csv,math,hashlib,collections as C
from scipy import ndimage as ndi
from pathlib import Path
p=Path(__file__).resolve().parent;b=p.parent;w=b/'livs-world-chronology-r02';r5=b/'livs-history-society-r05';found=b/'livs-founding-history-r02'; hist=b/'livs-historical-territory-r01'
used=set()
def tab(f):used.add(f);return list(csv.DictReader(f.read_text(encoding='utf-8-sig').splitlines(),delimiter='\t'))
def idx(rs,k):assert len(rs)==len({x[k] for x in rs});return {x[k]:x for x in rs}
def save(f,rows):
 assert rows
 with (p/f).open('w',encoding='utf-8',newline='') as z:
  wr=csv.DictWriter(z,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');wr.writeheader();wr.writerows(rows)
def dump(f,x):(p/f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def js(f):used.add(f);return json.loads(f.read_text())
def npz(f):used.add(f);return np.load(f)
z=npz(p/'geo-source/elevation-candidate.npz');h=z['height_m'];land=z['landmask'];ocean=z['oceanmask'];lake=~(land|ocean)
r=npz(p/'routed/watershed-candidate.npz');out=r['outlet_id'];acc=r['accum_cells'];route=r['next_cell'];spill=r['diagnostic_spill_m'];known=npz(r5/'geo-source/territory.npz');modern=known['territorial_index_candidate'];now=known['physical_land_candidate'];common=land&now
H,W=h.shape;N=H*W;K=4*math.pi*1250**2/N
assert js(p/'W60-replay-verification.json')['review_equal']
regions=idx(tab(w/'regional-ledger.tsv'),'id');geo=idx(tab(r5/'geo-177-crosswalk.tsv'),'country_id');anc=idx(tab(hist/'anchor-177.tsv'),'country_id');countries=idx(tab(found/'countries-177-lineage.tsv'),'country_id')
nidx={int(x['stable_grid_index']):c for c,x in geo.items()}
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);lon=(np.arange(W)+.5)*2*np.pi/W-np.pi;R=1250
def coord(i):y,x=divmod(int(i),W);return [round(math.degrees(lon[x]),5),round(math.degrees(lat[y]),5)]
def cell(lo,la):return min(H-1,max(0,int((1-math.sin(math.radians(la)))*750)))*W+int((lo+180)*W/360)%W
def wrap_label(mask):
 labels,n=ndi.label(mask);pa=np.arange(n+1)
 def root(k):
  while pa[k]!=k:pa[k]=pa[pa[k]];k=pa[k]
  return k
 for a1,a2 in zip(labels[:,0],labels[:,-1]):
  if a1 and a2:pa[root(a1)]=root(a2)
 return np.array([root(k) for k in range(n+1)])[labels]
component=wrap_label(common);polar_id=component.flat[cell(-6,-85.815)];polar=component==polar_id;assert polar_id>0
# Terrain-grade coarse metric: maximum among orthogonal common-land cell pairs; no grade inferred across water/missing height.
hf=h.astype(np.float32);slope=np.zeros((H,W),np.float32);nbcount=np.zeros((H,W),np.uint8);adjacc=np.zeros((H,W),np.int32);coast=np.zeros((H,W),bool)
ew=2*R*np.arcsin(np.cos(lat)*math.sin(math.pi/W));ns=R*np.abs(np.diff(lat))
for shift,axis,metric in [(1,1,ew[:,None]),(-1,1,ew[:,None]),(1,0,np.r_[1,ns][:,None]),(-1,0,np.r_[ns,1][:,None])]:
 neighbor=np.roll(common,shift,axis);on=common&neighbor;nbh=np.roll(hf,shift,axis);co=np.roll(ocean,shift,axis);same=on&(out==np.roll(out,shift,axis))
 if axis==0:
  if shift==1:on[0]=False;same[0]=False;co[0]=False
  else:on[-1]=False;same[-1]=False;co[-1]=False
 g=np.abs(hf-nbh)/(metric*1000)
 slope[on]=np.maximum(slope[on],g[on]);nbcount[on]+=1
 nacc=np.roll(acc,shift,axis);adjacc[same]=np.maximum(adjacc[same],nacc[same])
 coast|=co&common
# Exclude exact high-accumulation channel as a hypothetical building site; adjacent flow proxy is not actual potable water.
# 2+ orthogonal common neighbors, no C7 bedrock/ice inference. Two matched threshold sets.
base=common&~polar&(nbcount>=2)&(acc<1000)
strict=base&(h<=1500)&(slope<=.06)&(adjacc>=20)
relaxed=base&(h<=2400)&(slope<=.12)&(adjacc>=10)
assert np.all(~strict|relaxed)
oldids,oldcounts=np.unique(out[land],return_counts=True);oldcount=dict(zip(oldids.tolist(),oldcounts.tolist()))
nowids,nowcounts=np.unique(out[common],return_counts=True);nowcount=dict(zip(nowids.tolist(),nowcounts.tolist()))
strictcount=np.bincount(out[strict],minlength=int(out.max())+1);relaxedcount=np.bincount(out[relaxed],minlength=int(out.max())+1)
# Index grouped arrays by basin (rather than repeatedly scanning 4.5M cells)
ids=np.flatnonzero(common);key=out.ravel()[ids];sort=np.argsort(key,kind='stable');ids=ids[sort];key=key[sort];uniq,starts,counts=np.unique(key,return_index=True,return_counts=True);ranges={int(k):(s,s+n) for k,s,n in zip(uniq,starts,counts)}
def cells(k):
 s,e=ranges.get(k,(0,0));return ids[s:e]
def distances(i,ii):
 y,x=divmod(int(i),W);yy,xx=np.divmod(ii,W);return 2*R*np.arcsin(np.sqrt(np.clip(np.sin((lat[yy]-lat[y])/2)**2+np.cos(lat[y])*np.cos(lat[yy])*np.sin((lon[xx]-lon[x])/2)**2,0,1)))
ranks={}
for k,x in regions.items():
 i=cell(float(x['coarse_point_lon']),float(x['coarse_point_lat']));assert land.ravel()[i] and common.ravel()[i] and h.ravel()[i]==int(x['height_m']) and out.ravel()[i]==int(x['source_basin_id']);ranks[k]=i
cv_basin={int(x['source_basin_id']):k for k,x in regions.items()};assert len(cv_basin)==17
region_rows=[];sites=[];site_by_region={}
# Site selection is geography-only, no modern political labels. Distinct roles selected with actual cell condition, no forced substitution.
# Primary near original civilizational anchor; optional network node >=15km apart, within same historical basin, max adjacency accumulation.
for cv,r0 in regions.items():
 k=int(r0['source_basin_id']);i=ranks[cv];c=cells(k);st=c[strict.ravel()[c]];rx=c[relaxed.ravel()[c]]
 region_rows.append(dict(region_id=cv,name=r0['name'],original_anchor_cell=i,anchor_lon_lat=','.join(map(str,coord(i))),anchor_height_m=int(h.ravel()[i]),anchor_basin=k,source_basin_cells=oldcount[k],common_basin_cells=len(c),source_basin_area_km2=round(oldcount[k]*K,2),anchor_accum_cells=int(acc.ravel()[i]),anchor_coarse_max_grade=round(float(slope.ravel()[i]),6),strict_screen_cells=len(st),relaxed_screen_cells=len(rx),anchor_pass_strict=bool(strict.ravel()[i]),anchor_pass_relaxed=bool(relaxed.ravel()[i]),source_match=True,actual_water=False,historical_settlement_verified=False))
 picked=[]
 def add(role,j,criterion):
  picked.append(int(j));sites.append(dict(site_id=f'{cv}-SITE-{len(picked):02d}',region_id=cv,role=role,cell_id=int(j),lon=coord(j)[0],lat=coord(j)[1],height_m=int(h.ravel()[j]),coarse_max_grade=round(float(slope.ravel()[j]),6),accum_cells=int(acc.ravel()[j]),adjacent_flow_proxy=int(adjacc.ravel()[j]),same_basin=k,from_legacy_anchor_km=round(float(distances(i,np.array([j]))[0]),3),criterion=criterion,settlement_adopted=False,actual_water=False,actual_route=False))
 if len(st):
  ds=distances(i,st);add('near_anchor_waterbank_candidate',st[np.argmin(ds)],'same basin; strict bank, proximity only')
 elif len(rx):
  ds=distances(i,rx);add('relaxed_only_provisional_candidate',rx[np.argmin(ds)],'same basin; strict failed; relaxed only')
 if picked and len(st):
  ds=distances(picked[0],st);ok=st[(ds>=15)&(ds<=120)]
  if len(ok):
   # max adjacent accumulation, tie by cell ID, no route or actual water
   j=ok[np.argmax(adjacc.ravel()[ok])];add('secondary_catchment_exchange_candidate',j,'15–120km spherical separation; strict bank')
 # coast candidate independent of flood or fresh water; require same basin and coast, acceptable grade, at least 2 land neighbors.
 shore=c[coast.ravel()[c]&(h.ravel()[c]<=100)&(slope.ravel()[c]<=.12)&(nbcount.ravel()[c]>=2)&~polar.ravel()[c]]
 if len(shore):
  dd=distances(i,shore);j=shore[np.argmin(dd)]
  if not picked or all(float(distances(t,np.array([j]))[0])>=5 for t in picked):add('coastal_interface_candidate',j,'coastal common land; low grade; no port or water verified')
 site_by_region[cv]=picked
# CV17 small source basin: search another catchment on the same actual landmass, never force into a 5-cell basin.
alt=[];i=ranks['CV17'];same_component=(component==component.ravel()[i])&common
c=np.flatnonzero((same_component&strict&(out!=out.ravel()[i])).ravel())
if len(c):
 ds=distances(i,c);j=int(c[np.argmin(ds)]);k=int(out.ravel()[j])
 alt.append(dict(region_id='CV17',original_basin=int(out.ravel()[i]),original_basin_cells=oldcount[int(out.ravel()[i])],alternative_basin=k,alternative_basin_cells=oldcount[k],site_cell_id=j,lon=coord(j)[0],lat=coord(j)[1],height_m=int(h.ravel()[j]),coarse_max_grade=round(float(slope.ravel()[j]),6),adjacent_flow_proxy=int(adjacc.ravel()[j]),distance_from_original_anchor_km=round(float(distances(i,np.array([j]))[0]),3),same_common_land_component=True,scope='alternative nearby catchment only; original basin retained',actual_water=False,historical_site_adopted=False))
else:alt.append(dict(region_id='CV17',original_basin=int(out.ravel()[i]),original_basin_cells=oldcount[int(out.ravel()[i])],alternative_basin='',alternative_basin_cells='',site_cell_id='',lon='',lat='',height_m='',coarse_max_grade='',adjacent_flow_proxy='',distance_from_original_anchor_km='',same_common_land_component=False,scope='no strict alternative on same landmass',actual_water=False,historical_site_adopted=False))
save('CV17-alternative-catchment.tsv',alt)
save('civilization-17-basin-audit.tsv',region_rows);save('old-life-site-candidates.tsv',sites)
# Discover large catchments independently of modern countries. All W60 basins >=5000km2 retained incl C7 labeled nonhabitable diagnostic.
major=[];extra=[]
for k,n in sorted(oldcount.items(),key=lambda t:(-t[1],t[0])):
 if n*K<5000:continue
 c=cells(k);st=c[strict.ravel()[c]];rx=c[relaxed.ravel()[c]]
 cv=cv_basin.get(k,'');pp=int(np.sum(polar.ravel()[c]))
 if len(st):j=int(st[np.argmax(adjacc.ravel()[st])]);rule='strict'
 elif len(rx):j=int(rx[np.argmax(adjacc.ravel()[rx])]);rule='relaxed_only'
 else:j=-1;rule='no_site_pass'
 row=dict(basin_id=k,source_cells=n,common_cells=len(c),source_area_km2=round(n*K,2),existing_region=cv,polar_common_cells=pp,strict_candidates=len(st),relaxed_candidates=len(rx),proposed_site_cell=j if j>=0 else '',site_lon=coord(j)[0] if j>=0 else '',site_lat=coord(j)[1] if j>=0 else '',site_height_m=int(h.ravel()[j]) if j>=0 else '',screen=rule,role='additional_living_area_to_investigate' if not cv else 'existing_CV_basin_comparison',named_civilization_adopted=False,political_boundary_created=False)
 major.append(row)
 if not cv and j>=0:extra.append(row)
save('large-catchment-candidates.tsv',major)
# Map current 177 to older underlying geometric basins, cross national mapping NOT ancestry.
cross=[];cross_detail=[]
context=tab(b/'livs-founding-history-r01/historical-context-links.tsv');ctx=C.defaultdict(set)
for x in context:
 if x['region_id']:ctx[x['country_id']].add(x['region_id'])
for k,c in sorted(nidx.items()):
 m=(modern==k);cs=np.flatnonzero((m&common).ravel());ct=C.Counter(out.ravel()[cs].tolist());dom=ct.most_common(3);cvr=[(v,cnt) for v,cnt in ct.items() if v in cv_basin];ctx_sl=[cv_basin[v] for v,cnt in cvr if cv_basin[v] in ctx[c]]
 anchor=int(anc[c]['anchor_cell_id']);anbas=int(out.ravel()[anchor]) if common.ravel()[anchor] else ''
 for v,n in sorted(ct.items()):cross_detail.append(dict(country_id=c,basin_id=v,common_cells=n,legacy_civilization_context=cv_basin.get(v,''),historical_ancestry_confirmed=False))
 cross.append(dict(country_id=c,name=geo[c]['LIVS_name'],current_total_cells=int(m.sum()),common_W60_W108_cells=len(cs),unknown_old_terrain_cells=int(m.sum())-len(cs),distinct_old_basins=len(ct),dominant_basin_1=dom[0][0] if dom else '',dominant_basin_1_cells=dom[0][1] if dom else '',dominant_basin_2=dom[1][0] if len(dom)>1 else '',dominant_basin_3=dom[2][0] if len(dom)>2 else '',anchor_basin=anbas,era_context_candidates=';'.join(sorted(ctx[c])),physical_old_CV_basin_overlap=';'.join(f'{cv_basin[v]}:{cnt}' for v,cnt in sorted(cvr)),matching_context_overlap=';'.join(sorted(ctx_sl)),political_ancestry_confirmed=False))
save('country-basin-177.tsv',cross);save('country-basin-detail.tsv',cross_detail)
# Terrain layers for maps and optional route screening. Preserve exact W60 drainage, no new W108 watershed assumed.
np.savez_compressed(p/'life-screen-map.npz',strict=strict,relaxed=relaxed,common=common,coast=coast,polar=polar)
# Staging inputs for terrain-sensitive corridor comparison.
(p/'common-land.bin').write_bytes(np.ascontiguousarray(common,dtype=np.uint8).tobytes())
(p/'height.bin').write_bytes(np.ascontiguousarray(h,dtype='<i2').tobytes())
ex=tab(w/'exchange-ledger.tsv');br=tab(w/'bridge-drafts.tsv');routepairs=[]
for e in ex:
 a1,a2=e['from_region'],e['to_region'];i,j=ranks[a1],ranks[a2];routepairs.append((e['id'],a1,a2,i,j,int(component.ravel()[i]==component.ravel()[j])))
for e in br:
 a1,a2=e['from'],e['to'];i,j=ranks[a1],ranks[a2];routepairs.append((e['id'],a1,a2,i,j,int(component.ravel()[i]==component.ravel()[j])))
(p/'route-pairs.txt').write_text(''.join(' '.join(map(str,x))+'\n' for x in routepairs))
summary={'W60_source_land':int(land.sum()),'W108_current_land':int(now.sum()),'common_land':int(common.sum()),'W108_added_land_no_W60_height':int((now&~land).sum()),'W60_lost_land':int((land&~now).sum()),'source_drainage_outlets':len(oldcount),'original_basin_17_exact':len(region_rows),'strict_site_regions':sum(x['strict_screen_cells']>0 for x in region_rows),'relaxed_site_regions':sum(x['relaxed_screen_cells']>0 for x in region_rows),'CV_candidate_sites':len(sites),'CV17_alternative_site':bool(alt[0]['site_cell_id']),'CV_site_roles':dict(C.Counter(x['role'] for x in sites)),'large_basin_threshold_km2':5000,'large_basins_total':len(major),'large_basins_existing_cv':sum(bool(x['existing_region']) for x in major),'large_basins_extra_candidate_sites':len(extra),'large_basins_no_site':sum(x['screen']=='no_site_pass' for x in major),'large_basin_screen_summary':dict(C.Counter(x['screen'] for x in major)),'strict_cells':int(strict.sum()),'relaxed_cells':int(relaxed.sum()),'country_basins':len(cross),'country_basin_pairs':len(cross_detail),'countries_without_common_land':sum(x['common_W60_W108_cells']==0 for x in cross),'countries_all_common_land':sum(x['unknown_old_terrain_cells']==0 for x in cross),'countries_overlap_old_cv_basin':sum(bool(x['physical_old_CV_basin_overlap']) for x in cross),'countries_context_matches_physical_overlap':sum(bool(x['matching_context_overlap']) for x in cross),'route_candidates':len(routepairs),'same_common_land_component_pairs':sum(x[-1] for x in routepairs),'actual_hydrology_verified':False,'actual_historical_settlements_adopted':0,'actual_historic_boundaries_adopted':0,'production_authorization':False}
dump('audit.json',summary)
dump('source-hashes.json',{str(f.relative_to(b)):{'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'bytes':f.stat().st_size} for f in sorted(used)})
print(json.dumps(summary,ensure_ascii=False,indent=2))
