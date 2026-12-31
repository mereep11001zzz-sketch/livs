import numpy as np, scipy.ndimage as ndi, csv,json,hashlib,math,collections as C, subprocess,struct
from pathlib import Path
p=Path(__file__).resolve().parent;b=p.parent; r5=b/'livs-history-society-r05';r2=b/'livs-founding-history-r02';r1=b/'livs-founding-history-r01'; ref=b/'livs-pre2-world-reference-r01/source'
used=set()
def tab(f,sep='\t'):
 used.add(f);return list(csv.DictReader(f.read_text(encoding='utf-8-sig').splitlines(),delimiter=sep))
def idx(rs,k):assert len(rs)==len({x[k] for x in rs});return {x[k]:x for x in rs}
def save(f,rs):
 assert rs
 with (p/f).open('w',encoding='utf-8',newline='') as z:
  w=csv.DictWriter(z,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
def dump(f,x):(p/f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def npz(f):used.add(f);return np.load(f)
geo=idx(tab(r5/'geo-177-crosswalk.tsv'),'country_id');countries=idx(tab(r2/'countries-177-lineage.tsv'),'country_id');index=idx(tab(r5/'all-177-index.tsv'),'country_id');hubs=idx(tab(ref/'hub.csv',','),'hub_id');cond=idx(tab(b/'livs-country-specific-r01/source/conditions.csv',','),'country_id')
z=npz(r5/'geo-source/territory.npz');a=z['territorial_index_candidate'];land=z['physical_land_candidate'];ocean=npz(r5/'geo-source/combined-land-topology.npz')['largest_ocean_4near'];H,W=a.shape;N=H*W;K=4*math.pi*1250**2/N;assert a.shape==(1500,3000)
nidx={int(g['stable_grid_index']):c for c,g in geo.items()};assert len(nidx)==len(countries)==177
# Label physical mainland/island with wrap, no pole wrapping. IDs local to this run, not canon.
cc,n=ndi.label(land,structure=np.array([[0,1,0],[1,1,1],[0,1,0]]))
parent=np.arange(n+1)
def root(k):
 while parent[k]!=k:parent[k]=parent[parent[k]];k=parent[k]
 return k
for r in range(H):
 if land[r,0] and land[r,-1]:
  x,y=root(cc[r,0]),root(cc[r,-1]);parent[max(x,y)]=min(x,y)
remap=np.array([root(k) for k in range(n+1)]);cc=remap[cc];csize=C.Counter(cc[land].tolist());assert len(csize)==133
# Existing seat proxy; for five states without seat, choose interior cell in largest country/physical component near spherical centroid, NOT invented city.
# Preserves all present hub points; data known but ancient establishment not verified.
anchors=[];seeds=[];rows=np.arcsin(1-2*(np.arange(H)+.5)/H);cols=(np.arange(W)+.5)*2*np.pi/W-np.pi
for k,c in sorted(nidx.items()):
 q=index[c];g=geo[c];country=countries[c]
 if q['seat_id'] and q['seat_id'] in hubs:
  h=hubs[q['seat_id']];cell=int(h['W105_cell_id']);method='W105 government seat proxy';height=h['W120_Hstrict_height_candidate_m'];hub=q['seat_id']
 else:
  cand=np.flatnonzero(a.ravel()==k);labels=cc.ravel()[cand];big=C.Counter(labels).most_common(1)[0][0];cand=cand[labels==big]
  yr,xr=np.divmod(cand,W);x=np.cos(rows[yr])*np.cos(cols[xr]);y=np.cos(rows[yr])*np.sin(cols[xr]);zz=np.sin(rows[yr]);v=np.array([x.mean(),y.mean(),zz.mean()]);score=x*v[0]+y*v[1]+zz*v[2];cell=int(cand[np.argmax(score)]);method='largest physical land component centroid-nearest own cell, no city';height='';hub=''
 assert a.ravel()[cell]==k and land.ravel()[cell];rr,co=divmod(cell,W);seeds.append((k,cell))
 anchors.append(dict(country_id=c,current_grid=k,predecessor_id=country['predecessor_entity_candidate'],state_id=country['current_state_id'],anchor_cell_id=cell,anchor_lat_deg=math.degrees(rows[rr]),anchor_lon_deg=math.degrees(cols[co]),anchor_method=method,hub_id_proxy=hub,hub_height_candidate_m=height,country_median_height_m=cond[c]['Hstrict_median_height_m'],physical_component=int(cc.ravel()[cell]),component_cells=csize[cc.ravel()[cell]],historical_anchor_verified=False))
save('anchor-177.tsv',anchors)
(p/'land.bin').write_bytes(np.ascontiguousarray(land,dtype=np.uint8).tobytes());(p/'seeds.txt').write_text(''.join(f'{k} {c}\n' for k,c in seeds))
subprocess.run(['g++','-O3','-std=c++17',str(p/'landreach.cpp'),'-o',str(p/'landreach')],check=True)
subprocess.run([str(p/'landreach'),str(p/'land.bin'),str(p/'seeds.txt'),str(p/'reachable.bin'),'135'],check=True)
reach={}
with (p/'reachable.bin').open('rb') as f:
 while data:=f.read(8):
  k,n=struct.unpack('<II',data);rec=np.frombuffer(f.read(n*8),dtype=[('i','<u4'),('d','<f4')]);reach[k]=rec
assert set(reach)==set(nidx)
for ar in anchors:
 k=ar['current_grid'];rr=reach[k];cell=ar['anchor_cell_id'];assert all(land.ravel()[rr['i']]) and np.all(cc.ravel()[rr['i']]==cc.ravel()[cell]) and np.any((rr['i']==cell)&(rr['d']==0))
# Two scenario profiles: age bands measured from proposed nucleus-start, independent of modern borders.
# They are bounded candidate influence footprints, not claimed territories or realistically dated transport.
profiles={'R60':(20,40,60),'R100':(30,60,100),'R135':(45,90,135)}
years=[1400,1600,1800,2000,2200]
flat=a.ravel();known=np.isin(flat,list(nidx));protected=land.ravel()&~known
# Unknown / reserve: remain protected; candidate footprints do not assign ownership.
def stage(c,y):
 q=countries[c];py=int(q['predecessor_year_candidate']);fy=int(q['proposed_foundation_year']);ry=int(q['proposed_regime_transition_year'])
 if y<py:return 'inactive',None
 if y==py or y==fy or y==ry:return 'transition_year_unknown',None
 if y<fy:return 'precursor_grouping_candidate',py
 if y<ry:return 'prior_state_version_candidate',py
 return 'current_regime_candidate',py
def maps(y,profile):
 radii=profiles[profile];count=np.zeros(N,np.uint16);who=np.zeros(N,np.uint16);nearest=np.full(N,np.inf,np.float32);second=np.full(N,np.inf,np.float32);metadata=[]
 for k,c in sorted(nidx.items()):
  st,start=stage(c,y)
  if start is None:
   metadata.append((k,c,st,0,0,0,0));continue
  age=y-start;radius=radii[0 if age<100 else 1 if age<300 else 2]
  z=reach[k];m=z['d']<=radius;cell=z['i'][m];dd=z['d'][m]
  good=known[cell];occupied=cell[good];dist=dd[good]
  own=int(np.sum(flat[occupied]==k));other=len(occupied)-own;unalloc=int(np.sum(~good))
  metadata.append((k,c,st,radius,own,other,unalloc))
  count[occupied]+=1
  prev=nearest[occupied].copy();better=dist<prev
  second[occupied]=np.where(better,prev,np.minimum(second[occupied],dist))
  nearest[occupied]=np.minimum(prev,dist);who[occupied[better]]=k
 # Multiple reach = explicitly ambiguous; no nearest winner in exclusive map, ties remain multi.
 # One candidate footprint qualifies only as design reach, not a jurisdiction.
 exclusive=np.where(count==1,who,0).astype(np.uint16)
 assert not np.any((count>0)&protected) and not np.any((count>0)&~land.ravel())
 return count,exclusive,who,metadata
snapshots={};summary=[];country_rows=[];pairs=[]
for y in years:
 for profile in profiles:
  count,exclusive,who,meta=maps(y,profile)
  single=count==1;multi=count>1;none=known&(count==0)
  same=single&(exclusive==flat);diff=single&(exclusive!=flat)
  assert int(same.sum()+diff.sum()+multi.sum()+none.sum())==int(known.sum())
  summary.append(dict(year=y,profile=profile,active_anchors=sum(x[3]>0 for x in meta),ambiguous_transition_year=sum(x[2]=='transition_year_unknown' for x in meta),single_cells=int(single.sum()),multiple_cells=int(multi.sum()),unreached_current_land_cells=int(none.sum()),same_as_modern_seed_country_cells=int(same.sum()),other_modern_country_cells=int(diff.sum()),protected_cells=int(protected.sum()),physical_land_cells=int(land.sum()),historical_sovereignty_established=False))
  excnt=np.bincount(exclusive,minlength=65536);allcnt=np.bincount(flat,minlength=65536);rcnt=np.bincount(flat[same],minlength=65536);ocnt=np.bincount(flat[diff],minlength=65536);acnt=np.bincount(flat[multi],minlength=65536);ncnt=np.bincount(flat[none],minlength=65536)
  for k,c,st,radius,own,other,unalloc in meta:
   ex=int(excnt[k]);retained=int(rcnt[k]);target_other=int(ocnt[k]);target_amb=int(acnt[k]);target_none=int(ncnt[k])
   assert retained+target_other+target_amb+target_none==int(allcnt[k])
   country_rows.append(dict(year=y,profile=profile,country_id=c,stage=st,radius_km=radius,reachable_inside_modern=own,reachable_outside_modern=other,reachable_protected_ignored=unalloc,sole_candidate_footprint_cells=ex,target_current_country_cells=int(allcnt[k]),target_same=retained,target_other=target_other,target_ambiguous=target_amb,target_unreached=target_none))
  if profile=='R100':
   snapshots[f'y{y}_count']=count.reshape(H,W);snapshots[f'y{y}_single']=exclusive.reshape(H,W)
  if y==2200 and profile=='R100':
   m=diff;combo=np.stack([exclusive[m],flat[m]],axis=1);uv,ct=np.unique(combo,axis=0,return_counts=True)
   for (x,q),n in zip(uv,ct):pairs.append(dict(from_reach_label=nidx[int(x)],to_current_country=nidx[int(q)],cells=int(n),actual_transfer=False,reason='candidate influence / present country differs; evidence needed, not a transfer'))
save('snapshot-summary.tsv',summary);save('country-stage-comparison.tsv',country_rows);save('cross-label-2200.tsv',pairs)
np.savez_compressed(p/'candidate-snapshots.npz',**snapshots)
# Explicit current land boundaries and historical geometry candidate discussions for actual connected examples.
# For each present adjacency pair classify overlapping two reach footprints irrespective whether exclusive winner.
edges=tab(r1/'present-land-contact.tsv');border=[]
for e in edges:
 a1,a2=int(e['grid_a']),int(e['grid_b']);u=reach[a1];v=reach[a2];m=u['i'][u['d']<=100];n=v['i'][v['d']<=100];common=np.intersect1d(m,n,assume_unique=True)
 shared=np.sum(known[common])
 border.append(dict(country_a=e['country_a'],country_b=e['country_b'],current_contact_faces=e['contact_faces'],same_anchor_land_component=bool(cc.ravel()[dict(seeds)[a1]]==cc.ravel()[dict(seeds)[a2]]),both_reach_cells_at_100km=int(shared),scenario_scope='matched anchor reach, not dated claim',historic_border_known=False,legal_transfer_created=False))
save('present-boundary-327-assessment.tsv',border)
# Snapshot of two or more prospective jurisdictions as scenario geometric alternatives. Historical land component fixed for experiment only.
# No automatic political decision. Every cell falls into at most one geometric classification.
examples=[]
for c1,c2 in [('P011','P012'),('P143','P144'),('N20','P015'),('P116','P117')]:
 k1=int(geo[c1]['stable_grid_index']);k2=int(geo[c2]['stable_grid_index'])
 rr1=reach[k1];rr2=reach[k2];ids1=rr1['i'][rr1['d']<=100];ids2=rr2['i'][rr2['d']<=100]
 common=np.intersect1d(ids1,ids2);ownpair=(flat==k1)|(flat==k2);pair=np.flatnonzero(ownpair)
 sole1=np.intersect1d(np.setdiff1d(ids1,ids2,assume_unique=True),pair,assume_unique=True)
 sole2=np.intersect1d(np.setdiff1d(ids2,ids1,assume_unique=True),pair,assume_unique=True)
 overlap=np.intersect1d(common,pair,assume_unique=True);unreached=len(pair)-len(sole1)-len(sole2)-len(overlap)
 assert unreached>=0
 examples.append(dict(country_a=c1,country_b=c2,modern_pair_cells=len(pair),sole_reach_A=len(sole1),sole_reach_B=len(sole2),overlap=len(overlap),unreached=unreached,founding_A=countries[c1]['proposed_foundation_year'],founding_B=countries[c2]['proposed_foundation_year'],scope='100km two site comparison on current land; not boundary',formal=False))
save('four-pair-geometry.tsv',examples)
# 177 country integration plan: each candidate source only; all final extent differences remain prerequisites.
current=next(x for x in summary if x['year']==2200 and x['profile']=='R100')
endrows=[r for r in country_rows if r['year']==2200 and r['profile']=='R100'];plans=[]
for row in endrows:
 c=row['country_id'];q=countries[c];plans.append(dict(country_id=c,name=q['name'],state_id=q['current_state_id'],predecessor_id=q['predecessor_entity_candidate'],proposed_foundation_year=q['proposed_foundation_year'],predecessor_year=q['predecessor_year_candidate'],regime_year=q['proposed_regime_transition_year'],present_target_grid=geo[c]['stable_grid_index'],present_target_cells=row['target_current_country_cells'],retained_candidate_core_cells=row['target_same'],another_anchor_only_cells=row['target_other'],overlap_cells=row['target_ambiguous'],not_reached_cells=row['target_unreached'],required_history='candidate reach ≠ political territory; each actual land jurisdiction needs explicit effective instrument and parties',independent_verified_historical_shape='',formal=False))
save('territory-177-transition-gaps.tsv',plans)
# Candidate identity transitions cannot reset reach merely because a state is reformed or newly founded.
continuity=[]
for k,c in sorted(nidx.items()):
 q=countries[c];origin=int(q['predecessor_year_candidate']);date=int(q['proposed_regime_transition_year'])
 def radius(y):return profiles['R100'][0 if y-origin<100 else 1 if y-origin<300 else 2]
 before=radius(date-1) if date-1>origin else 0;after=radius(date+1)
 valid=after>=before
 continuity.append(dict(country_id=c,transition_year=date,origin_year=origin,pre_year_radius=before,post_year_radius=after,transition_year_stage=stage(c,date)[0],no_reset_pass=valid))
assert all(x['no_reset_pass'] and x['transition_year_stage']=='transition_year_unknown' for x in continuity)
save('transition-anchor-continuity.tsv',continuity)
# Count present country's occupied physical components that one historic anchor cannot reach by land alone.
island_gaps=[]
for ar in anchors:
 c=ar['country_id'];n=int(geo[c]['physical_land_components']);island_gaps.append(dict(country_id=c,physical_components=n,anchor_component=ar['physical_component'],other_physical_components=n-1,sea_connection_inferred=False))
save('separate-landmass-gaps.tsv',island_gaps)
report={'countries':len(anchors),'anchor_seat_proxies':sum(bool(x['hub_id_proxy']) for x in anchors),'anchor_no_hub_proxies':sum(not x['hub_id_proxy'] for x in anchors),'land_cells':int(land.sum()),'known_current_country_cells':int(known.sum()),'protected_other_land_cells':int(protected.sum()),'physical_components':len(csize),'map_years':years,'profiles':profiles,'snapshots_total':len(summary),'full_resolution_R100_saved':len(years),'candidate_country_stage_rows':len(country_rows),'present_boundary_pairs':len(border),'overlapping_reach_pairs_100km':sum(x['both_reach_cells_at_100km']>0 for x in border),'same_anchor_component_pairs':sum(x['same_anchor_land_component'] for x in border),'reach_records_total':sum(len(x) for x in reach.values()),'cell_area_km2':K,'difference_2200_R100':current,'cross_label_pairs_2200':len(pairs),'transition_anchor_non_reset_matches':sum(x['no_reset_pass'] for x in continuity),'countries_multiple_physical_landmasses':sum(x['other_physical_components']>0 for x in island_gaps),'other_physical_component_country_links':sum(x['other_physical_components'] for x in island_gaps),'actual_historical_territory_adopted':0,'actual_transfers':0,'actual_treaty_rights_created':0,'actual_game_executed':False,'production_authorization':False}
dump('audit.json',report)
dump('source-hashes.json',{str(f.relative_to(b)):{'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'bytes':f.stat().st_size} for f in sorted(used)})
print(json.dumps(report,ensure_ascii=False,indent=2))
