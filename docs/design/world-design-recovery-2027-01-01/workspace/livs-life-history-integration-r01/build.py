from pathlib import Path
import csv,json,collections as C, math,hashlib
import numpy as np
from scipy.ndimage import label
P=Path(__file__).resolve().parent; B=P.parent
def read(p):return list(csv.DictReader((B/p).read_text(encoding='utf-8-sig').splitlines(),delimiter='\t'))
def write(name,rows):
 with (P/name).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
a='livs-ancient-regions-r01/';m='livs-modern-geography-r01/';g='livs-history-society-r05/';h='livs-founding-history-r02/';p='livs-additional-life-regions-r01/'
source=json.loads((B/p/'source-hashes.json').read_text());assert all(hashlib.sha256((B/k).read_bytes()).hexdigest()==v for k,v in source.items())
geo=read(g+'geo-177-crosswalk.tsv'); country={int(r['stable_grid_index']):r for r in geo}
line={r['country_id']:r for r in read(h+'countries-177-lineage.tsv')}; old={r['country_id']:r for r in read(a+'country-basin-177.tsv')}
cv=read(m+'civilization-modern-crosswalk.tsv'); drafts={r['region_id']:r for r in read(a+'life-region-17-drafts.tsv')}; rev={r['id']:r for r in read(m+'life-site-revisit-proposals.tsv')}; lr=read(p+'109-life-region-drafts.tsv')
prior=read(p+'177-country-coverage.tsv')
db=np.load(B/m/'Hstrict-exact-geography.npz'); z,land,sea,out,acc=[db[k].ravel() for k in ['z','land','sea','out','acc']];H,W=db['land'].shape;N=H*W
terr=np.load(B/g/'geo-source/territory.npz')['territorial_index_candidate'].ravel();assert np.array_equal(land.astype(bool),np.load(B/g/'geo-source/territory.npz')['physical_land_candidate'].ravel())
ids=np.flatnonzero(land); area=C.Counter(out[ids]);valid=np.isin(terr[ids],list(country));pair,cnt=np.unique(out[ids][valid].astype(np.int64)*256+terr[ids][valid],return_counts=True); overlap=C.defaultdict(dict)
for pp,n in zip(pair,cnt):overlap[int(pp//256)][int(pp%256)]=int(n)
def loc(i):y,x=divmod(i,W);return (math.degrees(math.asin(1-2*(y+.5)/H)),(x+.5)*360/W-180)
cv_rows=[]; cv_context=[]; cv_own=C.defaultdict(list);cv_geo=C.defaultdict(list)
for c in cv:
 k=c['region_id']; v=rev[k+'-ANCHOR']; j=int(v['proposal_cell']); o=int(out[j]); own=country.get(int(terr[j])); lat,lon=loc(j)
 if own:cv_own[own['country_id']].append(k)
 cv_rows.append(dict(region_id=k,name=c['name'],old_cell=c['anchor_cell'],new_cell=j,old_outlet=c['old_outlet'],current_outlet=o,site_country=own['country_id'] if own else '',height_m=int(z[j]),lat=round(lat,5),lon=round(lon,5),current_basin_cells=area[o],site_rule=v['rule'],existing_early_draft=drafts[k]['early_livelihood_draft'],existing_network_draft=drafts[k]['network_draft'],existing_institution_draft=drafts[k]['institution_draft'],historical_ancestry=False))
 for idx,n in sorted(overlap[o].items(),key=lambda x:-x[1]):
  co=country[idx]['country_id'];cv_geo[co].append(k)
  cv_context.append(dict(region_id=k,country_id=co,overlap_cells=n,current_site_in_country=int(terr[j])==idx,legacy_context_match=k in old[co]['matching_context_overlap'].split(';'),historical_ancestry=False))
write('CV17-modern-crosswalk.tsv',cv_rows);write('CV17-modern-country-context.tsv',cv_context)
baseline=[]; covered=set()
for r in prior:
 co=r['country_id']; own=cv_own[co]; cvg=cv_geo[co]; direct=r['primary_ids'].split(';') if r['primary_ids'] else []
 oldcv=old[co]['matching_context_overlap']; geo1=bool(r['geographical_context_ids'] or cvg); direct1=bool(direct or own)
 baseline.append(dict(country_id=co,name=r['name'],CV_old_context_overlap=oldcv,CV17_current_anchor_ids=';'.join(own),CV17_current_basin_ids=';'.join(cvg),LR109_primary_ids=r['primary_ids'],LR109_current_basin_ids=r['geographical_context_ids'],current_geographic_overlap=geo1,current_primary_or_anchor_context=direct1,category='primary_or_anchor_candidate' if direct1 else ('basin_overlap_only' if geo1 else 'no_current_geographic_overlap'),historical_ancestry=False))
write('177-before-coverage.tsv',baseline)
print('baseline',C.Counter(r['category'] for r in baseline),'cv country',len(cv_geo),'cv anchor',len(cv_own),'overlap links',len(cv_context))
for r in baseline:
 if r['category']=='primary_or_anchor_candidate':continue
 co=r['country_id']; q=next(x for x in geo if x['country_id']==co);ll=line[co]
 print(co,r['name'],q['physical_class'],q['country_cells'],q['open_ocean_contact_cells_4'],'旧CV',r['CV_old_context_overlap'],'現在',r['category'],ll['predecessor_name'],ll['predecessor_year_candidate'],ll['decision_reason'])
# Compute local coarse geographic suitability independently across current country cells.
L=land.reshape(H,W).astype(bool); Z=z.reshape(H,W); O=out.reshape(H,W); A=acc.reshape(H,W); S=sea.reshape(H,W).astype(bool)
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);ew=2*1250*np.arcsin(np.cos(lat)*math.sin(math.pi/W));ns=1250*np.abs(np.diff(lat))
grade=np.zeros((H,W),np.float32);nb=np.zeros((H,W),np.uint8);adj=np.zeros((H,W),np.int32);coast=np.zeros((H,W),bool)
for shift,axis,metric in [(1,1,ew[:,None]),(-1,1,ew[:,None]),(1,0,np.r_[1,ns][:,None]),(-1,0,np.r_[ns,1][:,None])]:
 valid=L&np.roll(L,shift,axis);seaward=L&np.roll(S,shift,axis)
 if axis==0:
  if shift==1:valid[0]=False;seaward[0]=False
  else:valid[-1]=False;seaward[-1]=False
 slope=np.abs(Z.astype(np.float32)-np.roll(Z,shift,axis).astype(np.float32))/(metric*1000);grade[valid]=np.maximum(grade[valid],slope[valid]);nb[valid]+=1;coast|=seaward
 same=valid&(O==np.roll(O,shift,axis));adj[same]=np.maximum(adj[same],np.roll(A,shift,axis)[same])
T6=L&(nb>=2)&(Z>0)&(Z<=1500)&(grade<=.06)&(adj>=20)&(A<1000)
lowcoast=L&coast&(nb>=2)&(Z>0)&(Z<=150)&(grade<=.06)
gflat=grade.ravel();nflat=nb.ravel();af=adj.ravel();tf=T6.ravel();cf=coast.ravel();lc=lowcoast.ravel()
oldsites=set(int(x['current_site']) for x in lr)|set(int(x['new_cell']) for x in cv_rows)
oldbasins=set(int(x['current_outlet']) for x in lr+cv_rows)
cov_by={q['country_id']:q for q in baseline}
market={q['country_id']:int(q['cell_id']) for q in read(m+'five-country-sites.tsv') if q['role']=='regional_water_market_candidate'}
sites=[]
for g0 in geo:
 co=g0['country_id']; r=cov_by[co]
 if r['category']=='primary_or_anchor_candidate':continue
 idx=int(g0['stable_grid_index']); cids=np.flatnonzero((terr==idx)&land.astype(bool)); assert len(cids)==int(g0['country_cells'])
 l0=line[co];target=l0['predecessor_name']; coastal=(g0['physical_class']=='島嶼のみ' or any(w in target for w in ['浜','港','島','海丘','沿岸','湾'])) and cf[cids].any()
 # Prefer T6 near local land rather than requiring ancient navigation. Low-coast site is distinct screening.
 if co in market and tf[market[co]]:j=market[co];rule='prior_5_country_market_T6'
 else:
  candidates=cids[lc[cids]&tf[cids]] if coastal else cids[tf[cids]]
  if len(candidates): rule='coastal_T6' if coastal else 'local_T6'
  elif coastal and lc[cids].any():candidates=cids[lc[cids]];rule='coastal_interface_only'
  elif tf[cids].any():candidates=cids[tf[cids]];rule='local_T6_no_coastal_T6'
  else:
   candidates=cids[(nflat[cids]>=2)&(z[cids]>0)&(z[cids]<=1500)&(gflat[cids]<=.06)]
   if len(candidates):rule='relaxed_no_flow_assurance'
   else:candidates=cids;rule='coarse_reference_only'
  # stable ranking: maximize local adjacent flow evidence, avoid already selected previous anchors,
  # favor lower slope and reasonable height, no historical claim.
  if len(candidates)>1:
   unc=[int(k) for k in candidates if int(k) not in oldsites]
   if unc:candidates=np.array(unc)
  j=int(candidates[np.lexsort((candidates,z[candidates],gflat[candidates],-np.minimum(af[candidates],200)))[0]])
 assert int(terr[j])==idx and land[j]
 y,x=loc(j); o=int(out[j])
 sites.append(dict(country_id=co,name=g0['LIVS_name'],prev_category=r['category'],site_cell=j,lat=round(y,5),lon=round(x,5),height_m=int(z[j]),max_grade=round(float(gflat[j]),7),adjacent_acc_proxy=int(af[j]),same_basin_acc=int(acc[j]),coast_contact=bool(cf[j]),T6=bool(tf[j]),rule=rule,country_T6_count=int(tf[cids].sum()),country_lowcoast_count=int(lc[cids].sum()),current_outlet=o,basin_area_km2=round(area[o]*4*math.pi*1250**2/N,2),same_existing_basin=o in oldbasins,terminal='ocean' if o<=N else 'inland_water',predecessor=target,predecessor_id=l0['predecessor_entity_candidate'],predecessor_year=l0['predecessor_year_candidate'],physical_class=g0['physical_class'],actual_settlement=False,actual_water=False))
write('133-local-site-candidates.tsv',sites)
print('sites',C.Counter(x['rule'] for x in sites), 'strict',sum(x['T6'] for x in sites), 'locs',len(set(x['site_cell'] for x in sites)),'basins',len(set(x['current_outlet'] for x in sites)), 'existing basin',sum(x['same_existing_basin'] for x in sites))
for i,s in enumerate(sites,1):print(f"{s['country_id']} {s['name']} {s['predecessor']} {s['height_m']}m {'海岸' if s['coast_contact'] else '内陸'} {s['physical_class']} {s['rule']}")
auth={x[0]:x[1:] for x in [s.split('|') for s in (P/'local-authored.txt').read_text().splitlines() if s]}
assert len(auth)==len(sites)==133 and set(auth)==set(x['country_id'] for x in sites)
cv_auth=dict(s.split('|',1) for s in (P/'cv-authored.txt').read_text().splitlines() if s)
assert len(cv_auth)==17 and set(cv_auth)==set(x['region_id'] for x in cv_rows)
assert len({v[0] for v in auth.values()})==133
allregions=[]; transfers=[]; local=[]; windows=[]; allcontext=[]
# keep independent identities and prior 17/109 descriptions, do not create new civilization/sovereign id.
for x in cv_rows:
 co=x['site_country']; q=line[co]; rid=x['region_id'];j=int(x['new_cell']);o=int(x['current_outlet'])
 allregions.append(dict(region_id=rid,name=x['name'],type='legacy_17_civilization',site_cell=j,basin=o,country_reference=co,site_status='T6_prior_restored_anchor',predecessor=q['predecessor_entity_candidate'],formal_ancestry=False))
 transfers.append(dict(id=rid+'-MODERN-PREDECESSOR-PROPOSAL',region_id=rid,country_id=co,predecessor=q['predecessor_entity_candidate'],predecessor_name=q['predecessor_name'],recipient_year=int(q['predecessor_year_candidate']),earliest_receipt_year=int(q['predecessor_year_candidate']),practice=cv_auth[rid],source_type='CV17_existing_story_context',source_event_window_status='retain_old_events_date_and_order_to_review',historical_ancestry=False,adopted=False))
for x in lr:
 co=x['reference_country']; q=line[co];rid=x['region_id']
 allregions.append(dict(region_id=rid,name=x['life_region_name'],type='legacy_109_life_region',site_cell=int(x['current_site']),basin=int(x['current_outlet']),country_reference=co,site_status='T6_prior_rechecked',predecessor=x['predecessor_id'],formal_ancestry=False))
 transfers.append(dict(id=rid+'-TRANSFER',region_id=rid,country_id=co,predecessor=x['predecessor_id'],predecessor_name=x['reference_predecessor'],recipient_year=int(x['predecessor_year']),earliest_receipt_year=int(x['predecessor_year']),practice=x['local_institution_candidate'],source_type='LR109_preserved_hypothesis',source_event_window_status='prior_327_ordered_candidate_windows',historical_ancestry=False,adopted=False))
assert len(allregions)==126 and all(tf[x['site_cell']] for x in allregions)
assert len(transfers)==126
for x in sites:
 co=x['country_id'];n,early,exchange,inst=auth[co];rid='LOCAL-'+co+'-01';y=int(x['predecessor_year']);j=int(x['site_cell']);o=int(x['current_outlet'])
 # Historical stage windows not dated discoveries. If geographic evidence is weak, keep conditional story.
 stage=[(-2900,-901),(-900,599),(600,y-1)] if x['T6'] else [(-900,399),(400,799),(800,y-1)]
 assert stage[0][1]<stage[1][0] and stage[1][1]<stage[2][0] and stage[2][1]<y
 def win(t):
  def ya(k):return f'環暦前{-k}年' if k<0 else f'環暦{k}年'
  return ya(t[0])+'〜'+ya(t[1])
 ld=dict(**x,region_id=rid,life_region_name=n,early_draft=early,early_window=win(stage[0]),exchange_draft=exchange,exchange_window=win(stage[1]),institution_draft=inst,institution_window=win(stage[2]),hypothesis_kind='local_context_candidate_not_sovereign_state',physical_confidence='T6_geometric_only' if x['T6'] else 'conditional_story_geographic_siting_open',historical_ancestry=False,formal=False)
 local.append(ld)
 for k,(w,desc) in enumerate(zip(stage,[early,exchange,inst]),1):
  windows.append(dict(event_id=f'{rid}-PHASE-{k}',region_id=rid,phase=k,start_year=w[0],end_year=w[1],predecessor_event=f'{rid}-PHASE-{k-1}' if k>1 else '',description=desc,actual_event=False,formal=False))
 allregions.append(dict(region_id=rid,name=n,type='supplemental_local_history',site_cell=j,basin=o,country_reference=co,site_status=x['rule'],predecessor=x['predecessor_id'],formal_ancestry=False))
 transfers.append(dict(id=rid+'-TRANSFER',region_id=rid,country_id=co,predecessor=x['predecessor_id'],predecessor_name=x['predecessor'],recipient_year=y,earliest_receipt_year=y,practice=inst,source_type='local_authored_hypothesis',source_event_window_status='before_recipient_start_candidate_only',historical_ancestry=False,adopted=False))
assert len(allregions)==259 and len(set(x['region_id'] for x in allregions))==259 and len(local)==133 and len(windows)==399 and len(transfers)==259
# Current basin overlay for both old and supplemented; no history inferred from cell count.
for x in allregions:
 for idx,n in sorted(overlap[x['basin']].items(),key=lambda z:-z[1]):
  allcontext.append(dict(region_id=x['region_id'],country_id=country[idx]['country_id'],current_basin=x['basin'],overlap_cells=n,actual_historical_border=False,causal_ancestry=False))
write('133-local-history-drafts.tsv',local);write('399-local-event-windows.tsv',windows);write('259-region-index.tsv',allregions);write('259-predecessor-links.tsv',transfers);write('current-basin-context-all.tsv',allcontext)
# Audit prior 109 output links independently.
oldlinks=read(p+'country-basin-context.tsv')
expected={(x['region_id'],country[idx]['country_id'],n) for x in lr for idx,n in overlap[int(x['current_outlet'])].items()}
assert expected=={(x['region_id'],x['country_id'],int(x['current_basin_overlap_cells'])) for x in oldlinks}
# Verify predecessor IDs and year candidate preserved in all 259 links, each region linked exactly once.
for x in transfers:
 q=line[x['country_id']]
 assert x['predecessor']==q['predecessor_entity_candidate'] and x['recipient_year']==int(q['predecessor_year_candidate'])
 assert x['earliest_receipt_year']>=x['recipient_year']
for x in sites:
 i=x['site_cell']; assert int(terr[i])==int(next(q['stable_grid_index'] for q in geo if q['country_id']==x['country_id']))
 assert x['T6']==bool(tf[i]) and x['coast_contact']==bool(cf[i])
 assert x['same_existing_basin']==(x['current_outlet'] in oldbasins)
# exact groupings; multiple records share a site or flow. Family/tribe/settlement is not inferred.
bys=C.defaultdict(list);byb=C.defaultdict(list)
for x in allregions:bys[x['site_cell']].append(x);byb[x['basin']].append(x)
group=[]
for k,gg in bys.items():
 if len(gg)>1:group.append(dict(site_cell=k,region_ids=';'.join(x['region_id'] for x in gg),distinct_candidate_records=len(gg),distinct_physical_site=1,actual_settlements=0))
write('shared-site-groups.tsv',group)
coverage=[]
for r in baseline:
 c=r['country_id']; related=[x for x in transfers if x['country_id']==c];geoc=[x for x in allcontext if x['country_id']==c]
 assert len(related)>=1
 lr0=next((x for x in local if x['country_id']==c),None)
 anchor=next(x for x in geo if x['country_id']==c)
 coverage.append(dict(**r,integrated_region_ids=';'.join(x['region_id'] for x in related),candidate_transmission_count=len(related),modern_geographic_context_count=len(geoc),supplemental_local_site=lr0['site_cell'] if lr0 else '',siting_status=lr0['rule'] if lr0 else 'prior_T6_anchor',has_candidate_history=True,requires_location_review=bool(lr0 and not lr0['T6']),actual_historical_ancestry=False))
write('177-integrated-coverage.tsv',coverage)
counts=C.Counter(x['category'] for x in baseline);before_geos=177-counts['no_current_geographic_overlap']
audit=dict(countries=177,legacy_cv=17,legacy_lr=109,prior_candidate_records=126,countries_prior_primary_or_anchor=counts['primary_or_anchor_candidate'],prior_basin_only=counts['basin_overlap_only'],prior_no_modern_basin_overlap=counts['no_current_geographic_overlap'],prior_modern_basin_overlap_countries=before_geos,cv_current_anchor_countries=len([k for k,v in cv_own.items() if v]),cv_current_basin_overlap_countries=len([k for k,v in cv_geo.items() if v]),CV17_current_context_links=len(cv_context),lr109_overlap_links_verified=len(oldlinks),supplemental_local_histories=len(local),supplemental_island_only=sum(x['physical_class']=='島嶼のみ' for x in sites),supplemental_T6=sum(x['T6'] for x in sites),supplemental_conditional_coast=sum(x['rule']=='coastal_interface_only' for x in sites),supplemental_coarse_only=sum(x['rule']=='coarse_reference_only' for x in sites),supplemental_same_existing_basin=sum(x['same_existing_basin'] for x in sites),local_event_windows=len(windows),all_region_records=len(allregions),all_predecessor_hypotheses=len(transfers),all_unique_sites=len(bys),all_unique_basins=len(byb),all_shared_site_groups=len(group),all_geographic_links=len(allcontext),countries_with_hypotheses=sum(x['has_candidate_history'] for x in coverage),countries_geometric_T6_or_prior_anchor=sum(not x['requires_location_review'] for x in coverage),countries_needing_location_review=sum(x['requires_location_review'] for x in coverage),actual_historical_ancestry=0,actual_settlements=0,actual_historical_boundaries=0,formal_new_civilizations=0,production_authorization=False)
(P/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
inputs=[*source.keys(),p+'source-hashes.json',a+'country-basin-177.tsv',a+'life-region-17-drafts.tsv',p+'109-life-region-drafts.tsv',p+'177-country-coverage.tsv',p+'country-basin-context.tsv',m+'five-country-sites.tsv']
(P/'source-hashes.json').write_text(json.dumps({k:hashlib.sha256((B/k).read_bytes()).hexdigest() for k in inputs},indent=2)+'\n')
print(json.dumps(audit,ensure_ascii=False,indent=2))
