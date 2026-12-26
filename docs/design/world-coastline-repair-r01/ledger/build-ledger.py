#!/usr/bin/env python3
"""WORLD106 stable candidate mapping; no existing territorial cell may be overwritten."""
import argparse,csv,json,hashlib
from pathlib import Path
from collections import defaultdict,Counter,deque
import numpy as np
P=Path(__file__).resolve().parent
ap=argparse.ArgumentParser()
ap.add_argument('--design',default='/workspace/scratch/b46886e90ef6/livs-geo-cache/docs/design')
ap.add_argument('--source',default='/tmp/livs-w106-source')
ap.add_argument('--out',default=str(P))
ap.add_argument('--patch',action='append',default=[],help='repeat regional NPZ paths; row/col axes+2D land or sparse paired row/col/land 1D')
a=ap.parse_args();D=Path(a.design);S=Path(a.source);O=Path(a.out);O.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def ash(x):return sha(x.tobytes(order='C'))
def read(p):return json.loads(p.read_text())
def dump(n,v):(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def table(n,rs):
 if not rs:return
 with (O/n).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in r.items()} for r in rs)
H,W=1500,3000;AREA=4*np.pi*1250**2/(H*W)
review=read(D/'world-borders-r01/atlas-review.json');w71=read(D/'world-minashiro-r01/island-review.json');ids=review['id_grid_index'];codes=review['reference_coverage']['codes'];id_by={x:i for i,x in enumerate(ids)}
old=np.load(D/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index']
physical=np.load(S/'effective-physical.npz')['landmask'].astype(bool)
ref=np.load(S/'reference-raster.npz');source=ref['source'];core=ref['source_warped_core'];filled=ref['source_filled_same_land']
audit=read(S/'W105-natural-audit.json')
assert sha((S/'W105-natural-audit.json').read_bytes())=='c6fc7d880ea91e4e247a8633425e34d0cc37d42ca5b23e4d6bacc6d82cb29291'
assert sha((S/'reference-raster.npz').read_bytes())=='96b1f8c74ee2d3cc446d760feb1924fc8d85dea288b269b2fe02867f7259ab30'
assert old.shape==physical.shape==(H,W) and np.array_equal(old>0,physical)
assert ash(old)==w71['candidate_hashes']['atlas'];assert ash(core)==review['source_core_hash'] and ash(filled)==review['source_filled_hash']
assert len(ids)==175 and len(codes)==178 and len(review['territories'])==172 and len(set(ids))==len(ids)
assert ids[1:31]==[f'N{i:02}' for i in range(1,31)] and ids[31:173]==[f'P{i:03}' for i in range(1,143)]
# W105 exact unmasked fictional transform applied to the R03 source coordinate frame.
# All three patches (central_cut, suez_cut, south_cut) are outside the C6 R04 moved group.
yy,xx=np.mgrid[0:H,0:W];xn=xx/W*2-1;yn=1-yy/H*2
xsrc=(xn+.035*np.sin(np.pi*yn*1.4)+.035*np.cos(np.pi*xn-yn*2)*(1-yn**2)+.009*np.sin(3*np.pi*xn+yn*2)*(1-yn**2)+1)%2-1
ysrc=yn+(1-yn**2)*(.038*np.sin(np.pi*xn+yn*1.5)-.025*np.cos(2*np.pi*xn-yn*2)+.008*np.sin(3*np.pi*xn+yn*2))
sy=np.clip(np.rint((1-ysrc)*H/2).astype(int),0,H-1);sx=np.rint((xsrc+1)*W/2).astype(int)%W
warp=source[sy,sx]
lookup=defaultdict(list)
for t in review['territories']:
 for f in t['reference_footprints']:
  if f['code']!='NONE':lookup[f['code']].append(t['id'])
# All 177 reference geometries and 172 raw country candidates. New proposals stable nonordinal and not sovereign IDs.
lowref={q['code']:q for q in audit['low_overlap_lt75_source_codes']}
lowjur={q['country_id'] for q in audit['low_overlap_lt75_fictional_territories']}
assert len(lowref)==15 and len(lowjur)==10
zero={q['code'] for q in lowref.values() if q['R03_land_overlap_cells']==0}
assert zero=={'PSX','ARE','QAT','KWT','OMN'}
assert all(not lookup[c] for c in zero)
source_stats={q['code']:q for q in audit['source_overlap_all_features']}
token=lambda c:'W106-PENDING-REF-'+c if c!='NONE' else 'W106-PENDING-NO-REF'
numeric=lambda ix:175+ix
mapping=[]
for ix,c in enumerate(codes):
 q=source_stats.get(c,{})
 mapped=lookup[c]
 mapping.append({'reference_code_index':ix,'reference_code':c,'stable_existing_candidate_ids':mapped,'source_status':'unmapped_zero_overlap' if c in zero else 'source_reference_without_candidate' if not mapped else 'one_reference_to_multiple_candidates' if len(mapped)>1 else 'mapped_candidate','pending_token':token(c),'temporary_numeric_code':numeric(ix),'R03_warped_reference_cells':q.get('warped_cells_before_land_mask'),'R03_overlap_cells':q.get('R03_land_overlap_cells'),'R03_overlap_pct':q.get('R03_land_overlap_pct'),'cut_breakdown_lost':q.get('cut_breakdown_lost'),'W70_core_cells':q.get('R04_core_cells'),'W70_filled_cells':q.get('R04_filled_cells'),'legal_status':'not a legal/sovereign identity; no automatic new country'})
assert len(set(r['temporary_numeric_code'] for r in mapping))==178
countries=[]
for t in review['territories']:
 rid=t['id'];i=id_by[rid];orig_cells=int((old==i).sum())
 countries.append({'country_id':rid,'stable_grid_index':i,'W70_reference_codes':[f['code'] for f in t['reference_footprints'] if f['code']!='NONE'],'W70_source_cells':t['cell_count'],'W71_effective_cells':orig_cells,'low_overlap_lt75':rid in lowjur,'status':'existing candidate ID invariant; not sovereign adoption'})
dump('stable-id-mapping.json',{'schema':'WORLD106-stable-id-map-v1','source_commit_W105':'c11911dcc15f64ff192bb79a0d021e8840790541','source_atlas_sha256':ash(old),'reference_index_codes':codes,'existing_candidate_ids':countries,'reference_mappings':mapping,'unmapped_zero_overlap_tokens':{c:token(c) for c in sorted(zero)},'special_ids_preserved':{0:'OCEAN',173:ids[173],174:ids[174]},'temporary_numeric_policy':'175+reference_code_index; tokens are pending geometry mapping IDs, not new country IDs or P ordinal'})
table('source-mapping.csv',mapping);table('stable-country-ids.csv',countries)
# Patch parser accepts either 2-D axes or 1-D paired vectors. Optional ref label is checked exactly against canonical warp.
# Duplicate input changes are allowed only when equal. Conflicting proposals are held and old state preserved.
changes={};provenance=defaultdict(list);conflicts={};label_conflicts={};touched=set()
def integer_indices(z,k,n):
 q=np.asarray(z[k]); assert q.ndim==1 and np.issubdtype(q.dtype,np.integer),(k,q.shape,q.dtype)
 assert (q>=0).all() and (q<n).all(),k
 return q.astype(np.int64)
for path in a.patch:
 z=np.load(path,allow_pickle=False)
 r=integer_indices(z,'rows',H);c=integer_indices(z,'cols',W);l=np.asarray(z['land'])
 assert np.isin(l,[0,1]).all(),path
 if l.ndim==2:
  assert l.shape==(len(r),len(c)),(path,l.shape)
  rr,cc=np.meshgrid(r,c,indexing='ij')
 elif l.ndim==1:
  assert len(r)==len(c)==len(l),(path,l.shape)
  rr,cc=r,c
 else:raise ValueError(path+' unsupported land shape')
 l=l.astype(bool).ravel();rr=rr.ravel();cc=cc.ravel();flat=rr*W+cc
 assert len(np.unique(flat))==len(flat),path+' duplicate cells within one patch'
 q=None
 if 'reference_code_index' in z.files:
  q=np.asarray(z['reference_code_index'])
  assert q.size==l.size and np.issubdtype(q.dtype,np.integer) and (q>=0).all() and (q<len(codes)).all(),path+' ref label mismatch'
  q=q.ravel()
 for j,(idx,v) in enumerate(zip(flat.tolist(),l.tolist())):
  touched.add(idx)
  if idx in changes and changes[idx]!=v:conflicts[idx]={'prior_values':sorted({changes[idx],v}),'patches':provenance[idx]+[Path(path).name]}
  changes[idx]=v;provenance[idx].append(Path(path).name)
  if q is not None and v and not physical.ravel()[idx] and int(q[j])!=int(warp.ravel()[idx]):
   label_conflicts[idx]={'provided':int(q[j]),'canonical':int(warp.ravel()[idx]),'patch':Path(path).name}
candidate_land=physical.copy(); cf=candidate_land.ravel()
for idx,v in changes.items():
 if idx not in conflicts:cf[idx]=v
oldflat=old.ravel();bf=physical.ravel();wflat=warp.ravel()
added=set(np.flatnonzero(cf&~bf).tolist());removed=set(np.flatnonzero(~cf&bf).tolist())
# Do not overwrite existing land cells. Removed old territory remains as explicit spatial conflict, not erased.
proposal=old.copy();pf=proposal.ravel()
status=np.zeros((H,W),np.uint8);sf=status.ravel()
# status codes: 0 untouched,1 existing stable ID proposed for new land,2 new ref pending,3 old-core removed,4 conflicting patch,5 existing map-reference mismatch,6 ambiguous/detached assigned ref pending,7 ref mismatch pending,8 no ref pending.
for i in removed:sf[i]=3
for i in conflicts:sf[i]=4
for i in label_conflicts:
 if i not in conflicts:sf[i]=7
def neighbors(idx):
 y,x=divmod(idx,W)
 if y>0:yield idx-W
 if y<H-1:yield idx+W
 yield y*W+((x-1)%W);yield y*W+((x+1)%W)
# Each same-reference connected NEW land component must touch a retained old territory with matching existing ID.
# A lone existing mapping with no such touch is left pending (no automatic allocation of detached islands).
# For shared refs only one touching mapped ID -> proposal, two or more -> pending; no arbitrary nearest ID boundary.
unused=set(added)-set(label_conflicts);assignments=[];groupnum=0
while unused:
 i=min(unused);unused.remove(i);cidx=int(wflat[i]);c=codes[cidx];stack=[i];cells=[i];touch=set()
 while stack:
  j=stack.pop()
  for k in neighbors(j):
   if k in unused and int(wflat[k])==cidx:
    unused.remove(k);stack.append(k);cells.append(k)
   elif bf[k] and cf[k] and 1<=oldflat[k]<=172:
    touch.add(ids[int(oldflat[k])])
 candidates=set(lookup[c]);matching=touch&candidates;groupnum+=1
 choice=None;reason=None
 if c=='NONE':state=8;reason='no_transformed_source_reference'
 elif not candidates:state=2;reason='unmapped_source_reference_pending_new_identity_review'
 elif len(matching)==1:
  state=1;choice=next(iter(matching));reason='one_matching_adjacent_stable_id_and_same_reference_component'
 else:state=6;reason='multiple_matching_adjacent_ids' if len(matching)>1 else 'detached_or_no_matching_adjacent_stable_id'
 num=id_by[choice] if choice else numeric(cidx)
 pf[cells]=num;sf[cells]=state
 assignments.append({'component_min_cell_id':min(cells),'reference_code':c,'count':len(cells),'adjacent_old_country_ids':sorted(touch),'mapped_stable_ids':sorted(candidates),'adjacent_matching_ids':sorted(matching),'candidate_existing_country_id':choice,'pending_token':None if choice else token(c),'temporary_numeric_code':None if choice else num,'reason':reason,'status_code':state})
for idx in set(label_conflicts)&added:
 cidx=int(wflat[idx]);pf[idx]=numeric(cidx)
# Existing occupied reference overlap discrepancies for ANY touched existing cell, but not a proposed overwrite.
collision_rows=[]
for idx in sorted(touched):
 if not bf[idx] or not cf[idx] or not (1<=oldflat[idx]<=172):continue
 c=codes[int(wflat[idx])]
 if c=='NONE':continue
 if ids[int(oldflat[idx])] not in lookup[c]:
  collision_rows.append({'cell_id':idx,'country_id_retained':ids[int(oldflat[idx])],'source_reference_code':c,'mapped_candidate_ids':lookup[c],'patches':provenance[idx],'reason':'reference_geography_overlap_not_authority; no change'})
# W105 population/hub audit. Land removal can strand old population/hubs; no automatic relocation or population increase.
pop=np.load(S/'W105-population.npz');u=pop['urban_population'];r=pop['rural_population']
assert u.shape==r.shape==old.shape and int(u.sum())==350000000 and int(r.sum())==150000000
uf=u.ravel();rf=r.ravel();pops=uf+rf
hubs=read(S/'W105-hubs.json');hub_by=defaultdict(list)
for h in hubs:hub_by[int(h['cell_id'])].append({'country_id':h['country_id'],'hub_id':h['hub_id'],'kind':h.get('kind')})
affected=defaultdict(lambda:{'existing_land_removed':0,'proposed_new_land_cells':0,'removed_urban_population':0,'removed_rural_population':0,'removed_hubs':[],'retained_collision_cells':0})
removed_rows=[]
for idx in sorted(removed):
 rid=ids[int(oldflat[idx])]
 q=affected[rid];q['existing_land_removed']+=1;q['removed_urban_population']+=int(uf[idx]);q['removed_rural_population']+=int(rf[idx]);q['removed_hubs']+=hub_by[idx]
 removed_rows.append({'cell_id':idx,'country_id_retained':rid,'urban_population_candidate':int(uf[idx]),'rural_population_candidate':int(rf[idx]),'hubs':hub_by[idx],'patches':provenance[idx],'status':'blocker_existing_territory_and_population_retained; physical candidate conflicts'})
for i in added:
 if 1<=pf[i]<=172:affected[ids[int(pf[i])]]['proposed_new_land_cells']+=1
for q in collision_rows:affected[q['country_id_retained']]['retained_collision_cells']+=1
pending_count=sum(int(sf[i]) in [2,6,7,8] for i in added)
checks={'all_172_existing_ids_invariant':len(countries)==172 and len(set(q['country_id'] for q in countries))==172,'existing_cells_never_overwritten':np.array_equal(pf[bf],oldflat[bf]),'new_land_cells_have_nonzero_proposal':all(pf[i]>0 for i in added),'new_or_changed_index_only_on_added_land':set(np.flatnonzero(pf!=oldflat).tolist())==added,'all_patch_conflicts_held':all(cf[i]==bf[i] for i in conflicts),'all_removal_flags_preserved':all(sf[i]==3 and pf[i]==oldflat[i] for i in removed),'all_zero_overlap_reference_tokens_unique':len({token(c) for c in zero})==5,'pending_codes_outside_legacy':all(q['temporary_numeric_code']>=175 for q in mapping),'W105_world_population_unchanged_no_reallocation':int(u.sum())==350000000 and int(r.sum())==150000000,'new_land_has_no_W105_population':all(pops[i]==0 for i in added),'W105_low_source_and_country_counts_match':len(lowref)==15 and len(lowjur)==10}
assert all(checks.values()),checks
np.savez_compressed(O/'territorial-allocation-candidate.npz',territorial_index_candidate=proposal,physical_land_candidate=candidate_land,allocation_status=status)
table('added-components.csv',assignments);table('removed-existing-cells.csv',removed_rows);table('retained-reference-collisions.csv',collision_rows)
report={'schema':'WORLD106-stable-atlas-impact-v1','candidate_only':True,'formal_adoption':False,'reference_note':'R03 unmasked source warp, three cut regions only; no new legal borders, cities, or sovereign claims','patches':[{'name':Path(p).name,'sha256':sha(Path(p).read_bytes())} for p in a.patch],'sources':{'W71_atlas_decoded_sha256':ash(old),'W105_reference_core_sha256':ash(core),'W105_reference_filled_sha256':ash(filled),'physical_land_sha256':ash(physical),'W105_population_urban_sha256':ash(u),'W105_population_rural_sha256':ash(r),'W105_hubs_file_sha256':sha((S/'W105-hubs.json').read_bytes()),'source_audit_sha256':sha((S/'W105-natural-audit.json').read_bytes())},'land_cells_old':int(bf.sum()),'land_cells_candidate':int(cf.sum()),'new_land_cells':len(added),'removed_old_land_cells':len(removed),'mapped_new_cells':int((sf==1).sum()),'pending_new_cells':pending_count,'removed_existing_population_candidate':sum(int(pops[i]) for i in removed),'removed_hub_count':sum(len(hub_by[i]) for i in removed),'affected_existing_country_ids':dict(sorted(affected.items())),'new_reference_proposals_count_by_code':dict(Counter(codes[int(wflat[i])] for i in added if pf[i]>=175)),'overlap_conflicts':conflicts,'provided_label_conflicts':label_conflicts,'retained_reference_collision_count':len(collision_rows),'replacement_adoption_blocked':bool(removed or conflicts or label_conflicts or pending_count),'component_assignments':assignments,'removed_existing_cells':removed_rows,'checks':checks,'artifact_grid_hashes':{'territorial_index_candidate':ash(proposal),'physical_land_candidate':ash(candidate_land),'allocation_status':ash(status)},'note':'If existing land is removed, index is intentionally still retained on that candidate-water cell as blocker. Do not read proposal as a final spatial atlas. Pending >=175 are review tokens only.'}
dump('impact-audit.json',report)
dump('validation.json',{'passed':len(checks),'failed':[],'checks':checks,'allocation_status':'design only; no territory changes adopted','candidate_npz_sha256':sha((O/'territorial-allocation-candidate.npz').read_bytes()),'world_territory_mapping_preserved':True,'new_identity_adopted':0,'old_population_moved':0})
print(json.dumps({k:report[k] for k in ['land_cells_old','land_cells_candidate','new_land_cells','removed_old_land_cells','mapped_new_cells','pending_new_cells','removed_existing_population_candidate','removed_hub_count','retained_reference_collision_count','replacement_adoption_blocked']},ensure_ascii=False))
