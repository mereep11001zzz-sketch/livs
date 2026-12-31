from pathlib import Path
import csv,json,collections as C, math,hashlib
import numpy as np
P=Path(__file__).resolve().parent; B=P.parent
def read(p):return list(csv.DictReader((B/p).read_text(encoding='utf-8-sig').splitlines(),delimiter='\t'))
def write(name,rows):
 with (P/name).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
a='livs-ancient-regions-r01/';m='livs-modern-geography-r01/';g='livs-history-society-r05/';h='livs-founding-history-r02/'
source=read(a+'large-catchment-candidates.tsv')
rs={r['site_id']:r for r in read(m+'previous-life-site-rescreen.tsv')}
rev={r['id']:r for r in read(m+'life-site-revisit-proposals.tsv')}
geo=read(g+'geo-177-crosswalk.tsv'); country={int(r['stable_grid_index']):r for r in geo}
line={r['country_id']:r for r in read(h+'countries-177-lineage.tsv')}
cv=read(m+'civilization-modern-crosswalk.tsv')
db=np.load(B/m/'Hstrict-exact-geography.npz'); z,land,sea,out,acc=[db[k].ravel() for k in ['z','land','sea','out','acc']]
terr=np.load(B/g/'geo-source/territory.npz')['territorial_index_candidate'].ravel()
ids=np.flatnonzero(land); assert np.array_equal(land.astype(bool),np.load(B/g/'geo-source/territory.npz')['physical_land_candidate'].ravel())
area=C.Counter(out[ids]); valid=np.isin(terr[ids],list(country)); pairs,cnt=np.unique(out[ids][valid].astype(np.int64)*256+terr[ids][valid],return_counts=True)
overlap=C.defaultdict(dict)
for p,n in zip(pairs,cnt):overlap[int(p//256)][int(p%256)]=int(n)
def loc(i):y,x=divmod(i,3000);return (math.degrees(math.asin(1-2*(y+.5)/1500)),(x+.5)*.12-180)
def dist(i,j):
 l1,o1=map(math.radians,loc(i));l2,o2=map(math.radians,loc(j));return 2500*math.asin(min(1,math.sqrt(math.sin((l1-l2)/2)**2+math.cos(l1)*math.cos(l2)*math.sin((o1-o2)/2)**2)))
cvs={r['region_id']:int(rev[r['region_id']+'-ANCHOR']['proposal_cell']) for r in cv}
rows=[]; links=[]
for r in source:
 if r['existing_region'] or not r['proposed_site_cell']:continue
 old=r['basin_id']; sid='BASIN-'+old; s=rs[sid]; v=rev.get(sid); i=int(s['cell_id']); j=int(v['proposal_cell']) if v else i; o=int(out[j]); lat,lon=loc(j)
 assert i==int(r['proposed_site_cell']) and bool(land[j])
 overlaps=overlap[o]; c=country.get(int(terr[j])); rank=sorted(overlaps,key=lambda k:(-overlaps[k],k)); k=int(terr[j]) if c else (rank[0] if rank else None)
 ref=country[k] if k is not None else None; l=line[ref['country_id']] if ref else None
 cvsame=[v for v,k in cvs.items() if out[k]==o]
 near=sorted(cvs,key=lambda k:dist(j,cvs[k]))[0]
 terminal='open_ocean' if o<=len(land) else 'inland_water'
 row=dict(region_id='LR-W60-'+old,old_basin=old,old_site=i,current_site=j,site_rule=v['rule'] if v else 'retains_old_coordinate',distance_km=v['distance_km'] if v else '0',current_outlet=o,site_lat=round(lat,5),site_lon=round(lon,5),height=int(z[j]),grade=v['current_grade'] if v else s['current_max_grade'],adjacent_acc=v['adjacent_flow_proxy'] if v else s['current_adjacent_accum_proxy'],site_acc=int(acc[j]),current_basin_cells=area[o],current_basin_km2=round(area[o]*4*math.pi*1250**2/(1500*3000),2),terminal=terminal,site_country=c['country_id'] if c else '',site_country_name=c['LIVS_name'] if c else '',reference_country=ref['country_id'] if ref else '',reference_country_name=ref['LIVS_name'] if ref else '',reference_kind='site_overlay' if c else ('largest_country_overlap' if ref else 'no_country_overlap'),reference_predecessor=l['predecessor_name'] if l else '',predecessor_id=l['predecessor_entity_candidate'] if l else '',predecessor_year=l['predecessor_year_candidate'] if l else '',reference_decision=l['decision_reason'] if l else '',overlap_ids=';'.join(country[k]['country_id'] for k in rank),overlap_cells=';'.join(str(overlaps[k]) for k in rank),CV_same_basin=';'.join(cvsame),nearest_CV=near,nearest_CV_distance_km=round(dist(j,cvs[near]),2),coastal_terminal_distance_km=round(dist(j,o-1),2) if o<=len(land) else '')
 rows.append(row)
 for k in rank:
  l0=line[country[k]['country_id']]
  links.append(dict(region_id=row['region_id'],country_id=l0['country_id'],country_name=l0['name'],predecessor_id=l0['predecessor_entity_candidate'],predecessor_name=l0['predecessor_name'],predecessor_year=l0['predecessor_year_candidate'],current_basin_overlap_cells=overlaps[k],share_of_current_basin=round(overlaps[k]/area[o],7),site_in_country=int(terr[j])==k,relationship='present_geographic_context_only',actual_historical_territory=False,causal_ancestry=False))
assert len(rows)==109
write('109-site-crosswalk.tsv',rows);write('country-basin-context.tsv',links)
for n,r in enumerate(rows,1):
 print(f"{n:03} {r['old_basin']} {r['reference_country_name']} {r['reference_predecessor']} {r['predecessor_year']} lat{r['site_lat']:.0f} lon{r['site_lon']:.0f} h{r['height']} a{r['adjacent_acc']} basin{r['current_basin_cells']} {r['terminal']} d{r['coastal_terminal_distance_km']}km {' CV'+r['CV_same_basin'] if r['CV_same_basin'] else ''}")
print('SUMMARY',C.Counter(r['site_rule'] for r in rows),len(set(r['current_outlet'] for r in rows)),len(set(r['current_site'] for r in rows)),len(set(r['country_id'] for r in links)),len(links))
# Authored narrative is a distinct design input, not generated from country name.
auth=[s.split('|') for s in (P/'authored-109.txt').read_text().splitlines() if s]
assert len(auth)==109 and [int(x[0]) for x in auth]==list(range(1,110)) and all(len(x)==5 for x in auth)
assert len({x[1] for x in auth})==109
oldgroups=C.defaultdict(list); sitegroups=C.defaultdict(list)
for r in rows:
 oldgroups[r['current_outlet']].append(r['region_id']); sitegroups[r['current_site']].append(r['region_id'])
final=[];events=[];transmissions=[]
oldby={r['basin_id']:r for r in source}
for r,au in zip(rows,auth):
 n,name,early,market,join=au; y=int(r['predecessor_year'])
 # Dating windows are design placeholders: widely overlapping regional eras,
 # no geography->chronology inference. All three phases end before the recipient's start.
 high=abs(r['site_lat'])>=65
 if high:
  phase=[(-2900,-901),(-900,599),(600,y-1)]
 elif n in {'002','007','008','025','027','034','039','049','058','069','095','103','104','105'}:
  phase=[(-4900,-2901),(-2900,-901),(-900,y-1)]
 else:
  phase=[(-2900,-901),(-900,599),(600,y-1)]
 assert phase[0][1]<phase[1][0] and phase[1][1]<phase[2][0] and phase[2][1]<y
 def win(p):
  def yy(k):return f'環暦前{-k}年' if k<0 else f'環暦{k}年'
  return yy(p[0])+'〜'+yy(p[1])
 oldr=oldby[r['old_basin']]
 same=sitegroups[r['current_site']]
 f=dict(**r,review_no=n,life_region_name=name,old_basin_area_km2=oldr['source_area_km2'],early_draft=early,early_window=win(phase[0]),regional_exchange_draft=market,exchange_window=win(phase[1]),local_institution_candidate=join,local_institution_window=win(phase[2]),transmission_window=f'環暦{y}年以後（成立文書・史料出現日未確定）',same_current_basin_regions=';'.join(oldgroups[r['current_outlet']]),same_coordinate_regions=';'.join(same),shared_site=len(same)>1,settlement_type='seasonal_only_hypothesis_pending_climate' if high else 'regional_life_hypothesis_pending_climate_and_supply',predecessor_connection='hypothesized_cultural_practice_or_record_transfer_not_ancestry',actual_settlement=False,actual_historical_border=False,verified_historical_evidence=False,formal=False)
 final.append(f)
 for seq,(interval,desc,kind) in enumerate(zip(phase,[early,market,join],['LIFE','EXCHANGE','INSTITUTION']),1):
  events.append(dict(event_id=r['region_id']+'-'+kind,region_id=r['region_id'],region_name=name,proposed_era_start=interval[0],proposed_era_end=interval[1],source_event_candidate=r['region_id']+'-'+['LIFE','EXCHANGE'][seq-2] if seq>1 else '',candidate_description=desc,dated_event=False,actual_event=False))
 transmissions.append(dict(hypothesis_id=r['region_id']+'-TRANSFER',region_id=r['region_id'],source_event_candidate=r['region_id']+'-INSTITUTION',recipient_country=r['reference_country'],recipient_predecessor=r['predecessor_id'],recipient_start_candidate=y,earliest_transmission_year=y,source_window_end=phase[2][1],shared_coordinate=len(same)>1,record_or_practice_candidate=join,required_evidence='当時の独立資料・当事者・地理到達性・伝承経路・受領記録・年代を追加。現代地図の一致だけでは成立しない。',adopted=False,verified_ancestry=False))
write('109-life-region-drafts.tsv',final);write('327-event-window-candidates.tsv',events);write('109-precursor-transfer-hypotheses.tsv',transmissions)
coverage=[]
for g0 in geo:
 code=g0['country_id']; direct=[r['region_id'] for r in rows if r['reference_country']==code]; ctx=[r['region_id'] for r in links if r['country_id']==code]
 coverage.append(dict(country_id=code,name=g0['LIVS_name'],primary_hypothesis_count=len(direct),primary_ids=';'.join(direct),geographic_overlap_count=len(ctx),geographical_context_ids=';'.join(ctx),actual_ancestry=False))
write('177-country-coverage.tsv',coverage)
# Independent numerical acceptance checks.
db2=np.load(B/m/'Hstrict-exact-geography.npz'); H,W=db2['land'].shape
def check_site(r):
 i=r['current_site']; yy,xx=divmod(i,W); nb=[yy*W+(xx-1)%W,yy*W+(xx+1)%W]
 if yy:nb.append(i-W)
 if yy+1<H:nb.append(i+W)
 nb=[j for j in nb if land[j]]
 grades=[abs(int(z[i])-int(z[j]))/(1000*dist(i,j)) for j in nb]
 adj=max([int(acc[j]) for j in nb if out[j]==out[i]] or [0])
 assert len(nb)>=2 and 0<z[i]<=1500 and max(grades)<=.06 and adj>=20 and acc[i]<1000
 assert adj==int(r['adjacent_acc']) and abs(max(grades)-float(r['grade']))<2e-6
 if r['terminal']=='open_ocean':
  e=int(r['current_outlet'])-1
  ey,ex=divmod(e,W); ne=[ey*W+(ex-1)%W,ey*W+(ex+1)%W]+([e-W] if ey else [])+([e+W] if ey+1<H else [])
  assert land[e] and any(sea[j] for j in ne)
 else:
  assert int(r['current_outlet']) in lake_ids
lake_ids=set(np.unique(db2['lake']))-{0}
for r in rows:check_site(r)
assert len(set(r['region_id'] for r in rows))==109 and len(events)==327 and len(transmissions)==109
assert len(set(e['event_id'] for e in events))==327 and len(set(t['hypothesis_id'] for t in transmissions))==109
for t in transmissions:
 assert t['source_window_end']<t['recipient_start_candidate']==t['earliest_transmission_year']
assert sum(int(r['primary_hypothesis_count']) for r in coverage)==109
assert sum(int(r['geographic_overlap_count']) for r in coverage)==len(links)
report=dict(life_region_records=109,narratives=109,site_screen_rechecked=109,original_site_retained=sum(r['site_rule']=='retains_old_coordinate' for r in rows),alternatives=sum(r['site_rule']!='retains_old_coordinate' for r in rows),alternatives_different_basin=sum('different' in r['site_rule'] for r in rows),unique_current_sites=len(sitegroups),shared_coordinate_groups=sum(len(v)>1 for v in sitegroups.values()),shared_current_basin_groups=sum(len(v)>1 for v in oldgroups.values()),unique_current_basins=len(oldgroups),same_existing_cv_basin_records=sum(bool(r['CV_same_basin']) for r in rows),current_basins_ge5000_unique=sum(area[o]*4*math.pi*1250**2/(1500*3000)>=5000 for o in oldgroups),current_records_ge5000=sum(r['current_basin_km2']>=5000 for r in rows),ocean_terminal_records=sum(r['terminal']=='open_ocean' for r in rows),inland_terminal_records=sum(r['terminal']=='inland_water' for r in rows),high_latitude_seasonal_review=sum(abs(r['site_lat'])>=65 for r in rows),candidate_event_windows=len(events),candidate_predecessor_transfer_hypotheses=len(transmissions),primary_country_coverage=sum(bool(c['primary_ids']) for c in coverage),other_geographic_context_only=sum(bool(c['geographical_context_ids']) and not c['primary_ids'] for c in coverage),country_overlap_coverage=sum(bool(c['geographical_context_ids']) for c in coverage),country_overlap_links=len(links),countries_without_overlap=sum(not c['geographical_context_ids'] for c in coverage),actual_ancestry=0,actual_history_events=0,actual_historical_boundaries=0,formal_settlements=0,production_authorization=False)
(P/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
inputs=[a+'large-catchment-candidates.tsv',m+'previous-life-site-rescreen.tsv',m+'life-site-revisit-proposals.tsv',m+'civilization-modern-crosswalk.tsv',m+'Hstrict-exact-geography.npz',g+'geo-177-crosswalk.tsv',g+'geo-source/territory.npz',h+'countries-177-lineage.tsv']
(P/'source-hashes.json').write_text(json.dumps({x:hashlib.sha256((B/x).read_bytes()).hexdigest() for x in inputs},indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
