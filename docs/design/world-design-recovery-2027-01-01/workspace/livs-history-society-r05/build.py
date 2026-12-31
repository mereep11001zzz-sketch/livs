from pathlib import Path
import csv,json,hashlib,collections,math
P=Path(__file__).resolve().parent;R=P.parent
S=R/'livs-history-society-r01';W=R/'livs-world-chronology-r02';G=R/'livs-country-specific-r01';T=R/'livs-time-adopted-r01'; Q=R/'livs-history-society-r02'; V=R/'livs-history-society-r03'; J=R/'livs-history-society-r04'
def read(p):return list(csv.DictReader(p.open(encoding='utf-8'),delimiter='\t'))
def rows(root,pattern):return [r for f in sorted(root.glob(pattern)) for r in read(f)]
def jl(root,pattern):return [json.loads(l) for f in sorted(root.glob(pattern)) for l in f.read_text().splitlines() if l]
def put(n,data):
 with (P/n).open('w',encoding='utf-8',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(data)
def jsonl(n,data):
 (P/n).write_text(''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in data))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
prior=json.loads((S/'packet-hashes.json').read_text())
for f in [*S.glob('country-society-*.tsv'),*S.glob('country-dossier-*.jsonl'),*S.glob('individual-history-drafts-*.jsonl'),S/'authored-drafts.tsv',S/'summary.json']:
 assert f.name in prior and sha(f)==prior[f.name]['sha256'],f
soc={r['country_id']:r for r in rows(S,'country-society-*.tsv')};geo={r['country_id']:r for r in rows(G,'country-setting-*.tsv')};doss={r['country_id']:r for r in jl(S,'country-dossier-*.jsonl')}
assert len(soc)==len(geo)==len(doss)==177 and set(soc)==set(geo)==set(doss)
assert all(soc[k]['name']==geo[k]['name_candidate']==doss[k]['name'] for k in soc)
assert sum(r['population_P0'] for r in doss.values())==sum(r['population_P1_diagnostic'] for r in doss.values())==500_000_000
assert sum(r['urban_P0'] for r in doss.values())==sum(r['urban_P1_diagnostic'] for r in doss.values())==350_000_000
old={r['country_id'] for r in read(S/'authored-drafts.tsv')};assert len(old)==37
source_old_events=jl(S,'individual-history-drafts-*.jsonl');assert len(source_old_events)==111
world=json.loads((W/'events-extended.json').read_text());assert len(world)==95
regional={r['id']:r for r in read(W/'regional-ledger.tsv')};assert len(regional)==17
time=json.loads((T/'standard.json').read_text());assert time['real_minutes_per_world_day']==185 and time['year_days']==365 and time['decision']=='adopted_design_baseline'
month_days=[31,28,31,30,31,30,31,31,30,31,30,31]
weekday=['月','火','水','木','金','土','日']
draft_c2=[l.split('|') for l in (Q/'c2-authored.txt').read_text().splitlines() if l]
draft_c3=[l.split('|') for l in (V/'c3-authored.txt').read_text().splitlines() if l]
draft_other=[l.split('|') for l in (J/'other-authored.txt').read_text().splitlines() if l]
draft_island=[l.split('|') for l in (P/'island-authored.txt').read_text().splitlines() if l]
draft=draft_c2+draft_c3+draft_other+draft_island
assert all(len(r)==17 for r in draft)
target2={r['country_id'] for r in soc.values() if r['continent']=='C2' and r['country_id'] not in old}
target3={r['country_id'] for r in soc.values() if r['continent']=='C3' and r['country_id'] not in old}
target4={r['country_id'] for r in soc.values() if r['continent'] in ('C1','C4','C5') and r['country_id'] not in old}
target5={r['country_id'] for r in soc.values() if r['continent']=='未確定' and r['country_id'] not in old}
target=target2|target3|target4|target5
assert len(target5)==len(draft_island)==25 and {r[0] for r in draft_island}==target5
assert len(target4)==len(draft_other)==28 and {r[0] for r in draft_other}==target4
assert collections.Counter(soc[k]['continent'] for k in target4)=={'C1':13,'C4':6,'C5':9}
assert len(target2)==len(draft_c2)==42 and {r[0] for r in draft_c2}==target2
assert len(target3)==len(draft_c3)==45 and {r[0] for r in draft_c3}==target3
assert len(target)==len(draft)==140 and len(old|target)==177
names_existing={r['language_name_candidate'] for r in doss.values() if r['language_name_candidate']}
new_names=[r[-2] for r in draft];assert len(names_existing)==35 and len(set(new_names))==140 and not names_existing&set(new_names)
assert len({r[10] for r in draft})==140
def day_range(y):return [365*y,365*(y+1)]
def label(y):
 a=2301+y
 return f'環暦{a}年' if a>0 else f'環暦前{1-a}年'
# Only year interval conversion, no retroactive history dates.
converted=[]
for e in world:
 y=e['time_relative_world_year'];lo,hi=day_range(y)
 assert y<0 and e['year_label']==label(y)
 converted.append(dict(event_id=e['event_id'],source='world_chronology_R02',year_label=e['year_label'],relative_year_start=y,relative_year_end_inclusive=y,world_day_start=lo,world_day_end_exclusive=hi,month='',day='',precision='year_original_candidate',formal=False))
for e in source_old_events:
 a,b=e['relative_year_range'];assert a<=b<0
 converted.append(dict(event_id=e['event_id'],source='country_history_R01',year_label=label(a)+'〜'+label(b),relative_year_start=a,relative_year_end_inclusive=b,world_day_start=365*a,world_day_end_exclusive=365*(b+1),month='',day='',precision='year_range_original_candidate',formal=False))
new=[];cards=[];fest=[];geo_warnings=[]
for r in draft:
 # draft field order: 0 CID, 1/4/7 years, 2/5/8 titles, 3/6/9 text,
 # 10 festival title, 11 month, 12 day, 13 experience, 14 venue, 15 language, 16 dependency.
 cid,y1,n1,e1,y2,n2,e2,y3,n3,e3,fn,mo,da,experience,venue,lang,dependency=r
 years=list(map(int,[y1,y2,y3]));mo=int(mo);da=int(da)
 assert 1<=years[0]<years[1]<years[2]<2301 and 2191<=years[2]
 assert 1<=mo<=12 and 1<=da<=month_days[mo-1]
 s=soc[cid];g=geo[cid];d=doss[cid];nearest=s['nearest_survey_only'];assert nearest in regional
 ev_ids=[f'{cid}-HD0{x}' for x in [1,2,3]]
 for i,(yr,title,meaning,role) in enumerate(zip(years,[n1,n2,n3],[e1,e2,e3],['生活圏の記録候補','現代制度への政治的転換候補','現代制度の具体的実施候補'])):
  y=yr-2301;lo,hi=day_range(y);new.append(dict(event_id=ev_ids[i],country_id=cid,relative_year_candidate=y,year_label=label(y),world_day_start=lo,world_day_end_exclusive=hi,year_precision='proposed_author_year_not_attested',month=None,day=None,title=title,description=meaning,role=role,parents=[] if i==0 else [ev_ids[i-1]],nearest_context_for_survey=nearest,ancestry_established=False,actual_verified=False,formal=False,conditions_to_verify=dependency))
  converted.append(dict(event_id=ev_ids[i],source='country_history_R02_new' if cid in target2 else 'country_history_R03_new' if cid in target3 else 'country_history_R04_new' if cid in target4 else 'country_history_R05_new',year_label=label(y),relative_year_start=y,relative_year_end_inclusive=y,world_day_start=lo,world_day_end_exclusive=hi,month='',day='',precision='proposed_year_not_verification',formal=False))
 length=7 if cid in ('P109','P059','P068','P003','P006','P021','P030','P075','P005','P036','P065','P111','P115') else 1
 startday=sum(month_days[:mo-1])+da-1
 assert startday+length<=365
 fid=cid+'-CF01';language_id=cid+'-LANG01'
 for y in range(2301,2308):
  dayindex=(y-2301)*365+startday
  fest.append(dict(country_id=cid,festival_id=fid,occurrence_id=f'{fid}-{y}',year=y,month=mo,day=da,world_day_index=dayindex,weekday_if_RE2301_Mon=weekday[dayindex%7],duration_world_days=length,real_running_minutes=185*length,calendar_status='candidate_recurrence_no_event_or_public_holiday_created'))
 cards.append(dict(country_id=cid,name=s['name'],continent=s['continent'],land_area_km2=g['design_land_km2'],median_height_m=g['Hstrict_median_height_m'],coastal_cells=int(g['coastal_cells']),hub_count=int(g['existing_hubs']),government=s['government'],territory=s['territory'],seat_candidate=s['seat_name_candidate'],seat_id=s['seat_old_id'],currency=s['currency'],currency_code=s['currency_code'],land=s['land'],justice=s['justice'],health=s['health'],education=s['education'],pension=s['pension'],unemployment=s['unemployment'],tax=s['tax'],local=s['local'],near_context_only=nearest,industry_source=s['industry'],history_early=f'環暦{years[0]}年 {n1}：{e1}',history_transition=f'環暦{years[1]}年 {n2}：{e2}',modern_system=f'環暦{years[2]}年 {n3}：{e3}',festival_candidate=fn,festival_month=mo,festival_day=da,festival_duration_days=length,player_experience=experience,venue_candidate=venue,language_id_candidate=language_id,language_name_candidate=lang,language_family='',actual_ancestry='',religion='',actual_supply='',condition=dependency,status='individually_authored_draft_not_adopted'))
# Preserve all previous institutions, add independent overlays only: no rewriting R01 dossier.
cards_by={r['country_id']:r for r in cards}
allindex=[]
for cid,s in soc.items():
 d=doss[cid];c=cards_by.get(cid);v='R01_individual' if cid in old else 'R02_individual' if cid in target2 else 'R03_individual' if cid in target3 else 'R04_individual' if cid in target4 else 'R05_individual' if cid in target5 else 'R01_survey_only'
 allindex.append(dict(country_id=cid,name=s['name'],continent=s['continent'],government=s['government'],territory=s['territory'],seat_name=s['seat_name_candidate'],seat_id=s['seat_old_id'],currency_code=s['currency_code'],population_P0=d['population_P0'],population_P1_diagnostic=d['population_P1_diagnostic'],old_history_status=s['scope'],current_history_status=v,language_name_candidate=c['language_name_candidate'] if c else d['language_name_candidate'],language_family_candidate=d['language_family_candidate'],formal_history=False,formal_institution=False,actual_supply_verified=False))
 if c:
  assert d['government_seat_name_candidate']==c['seat_candidate'] and d['governance_form']==c['government'] and d['territorial_form']==c['territory']
  assert d['currency']['code']==c['currency_code'] and d['land_label']==c['land'] and d['justice']['court_label']==c['justice']
  assert d['ratified_orgs']==[]
  for k in ['health','education','pension','unemployment']:assert d['service_labels'][k]==c[k]
 # flag potential geographic uncertainty, not silently infer nonexistent coast
 if s['continent'] in ('C1','C1島嶼','C2','C2島嶼','C3','C4','C5','C6','C6島嶼') and int(geo[cid]['coastal_cells'])==0 and any(x in s['industry'] for x in ['海岸','海運','港湾']):
  geo_warnings.append(dict(country_id=cid,name=s['name'],coastal_cells=0,old_industry=s['industry'],decision='keep prior candidate; actual coast/port/access must be resolved, no historical port assertion'))
assert len(new)==420 and len(fest)==980 and len(cards)==140 and len(converted)==626
assert len({r['event_id'] for r in converted})==626
assert len({r['occurrence_id'] for r in fest})==980
for cid in target:
 seq=[e for e in new if e['country_id']==cid];assert len(seq)==3 and [e['parents'] for e in seq]==[[],[seq[0]['event_id']],[seq[1]['event_id']]] and seq[0]['relative_year_candidate']<seq[1]['relative_year_candidate']<seq[2]['relative_year_candidate']
 seq=[x for x in fest if x['country_id']==cid];assert all(b['world_day_index']-a['world_day_index']==365 for a,b in zip(seq,seq[1:])) and len({x['weekday_if_RE2301_Mon'] for x in seq})==7
assert collections.Counter(r['current_history_status'] for r in allindex)=={'R01_individual':37,'R02_individual':42,'R03_individual':45,'R04_individual':28,'R05_individual':25}
assert sum(bool(r['language_name_candidate']) for r in allindex)==175
# Exact R02 comparison before publishing new append-only tables.
c2=[r for r in cards if r['country_id'] in target2];c3=[r for r in cards if r['country_id'] in target3]
c2h=[e for e in new if e['country_id'] in target2];c3h=[e for e in new if e['country_id'] in target3]
c2f=[r for r in fest if r['country_id'] in target2];c3f=[r for r in fest if r['country_id'] in target3]
def stringrow(r):return {k:str(v) for k,v in r.items()}
assert [stringrow(r) for r in c2]==read(Q/'c2-country-drafts.tsv')
assert c2h==jl(Q,'c2-history-126.jsonl')
assert [stringrow(r) for r in c2f]==read(Q/'festival-7year-294.tsv')
assert [stringrow(r) for r in converted[:332]]==read(Q/'history-365-year-intervals.tsv')
assert len(c3h)==135 and len(c3f)==315
assert [stringrow(r) for r in cards[:87]]==read(V/'combined-country-drafts-87.tsv')
assert new[:261]==jl(V,'combined-history-261.jsonl')
assert [stringrow(r) for r in fest[:609]]==read(V/'festival-7year-609.tsv')
assert [stringrow(r) for r in converted[:467]]==read(V/'history-365-year-intervals.tsv')
assert [stringrow(r) for r in cards[:115]]==read(J/'combined-country-drafts-115.tsv')
assert new[:345]==jl(J,'combined-history-345.jsonl')
assert [stringrow(r) for r in fest[:805]]==read(J/'festival-7year-805.tsv')
assert [stringrow(r) for r in converted[:551]]==read(J/'history-365-year-intervals.tsv')
prior_index={r['country_id']:r for r in read(J/'all-177-index.tsv')}
for r in allindex:
 if r['country_id'] not in target5:assert stringrow(r)==prior_index[r['country_id']]
 else:
  for k,v in stringrow(r).items():
   if k not in ('current_history_status','language_name_candidate'):assert v==prior_index[r['country_id']][k]
island=[r for r in cards if r['country_id'] in target5];islandh=[r for r in new if r['country_id'] in target5];islandf=[r for r in fest if r['country_id'] in target5]
assert len(island)==25 and len(islandh)==75 and len(islandf)==175
put('all-177-index.tsv',allindex);put('island-country-drafts.tsv',island);jsonl('island-history-75.jsonl',islandh);put('combined-country-drafts-140.tsv',cards);jsonl('combined-history-420.jsonl',new);put('history-365-year-intervals.tsv',converted);put('festival-7year-980.tsv',fest);put('geography-conflicts.tsv',geo_warnings)
rawgeo={r['country_id']:r for r in read(P/'geo-177-crosswalk.tsv')}
assert len(rawgeo)==177 and all(rawgeo[k]['physical_class']=='島嶼のみ' for k in target5)
merged=[]
for r in allindex:
 g=rawgeo[r['country_id']];assert g['LIVS_name']==r['name'] and g['original_continent_label']==r['continent']
 merged.append(dict(**r,geo_reference=g['real_geography_reference'],geo_forum_candidate=g['forum_candidate'],geo_physical_class=g['physical_class'],geo_mainland_components=g['mainland_components'],geo_nearest_mainland=g['nearest_mainland_candidate'],geo_nearest_mainland_km=g['nearest_mainland_km'],geo_ocean_contact_cells=g['open_ocean_contact_cells_4'],geography_political_affiliation_adopted=False))
put('all-177-history-geography.tsv',merged)
assert sum(r['continent']=='未確定' for r in merged)==32
refs=[*S.glob('country-society-*.tsv'),*S.glob('country-dossier-*.jsonl'),*S.glob('individual-history-drafts-*.jsonl'),S/'authored-drafts.tsv',S/'summary.json',S/'packet-hashes.json',W/'events-extended.json',W/'regional-ledger.tsv',W/'audit.json',*G.glob('country-setting-*.tsv'),T/'standard.json',Q/'c2-authored.txt',Q/'c2-country-drafts.tsv',Q/'c2-history-126.jsonl',Q/'festival-7year-294.tsv',Q/'history-365-year-intervals.tsv',Q/'audit.json',V/'c3-authored.txt',V/'combined-country-drafts-87.tsv',V/'combined-history-261.jsonl',V/'festival-7year-609.tsv',V/'history-365-year-intervals.tsv',V/'all-177-index.tsv',V/'audit.json',J/'other-authored.txt',J/'combined-country-drafts-115.tsv',J/'combined-history-345.jsonl',J/'festival-7year-805.tsv',J/'history-365-year-intervals.tsv',J/'all-177-index.tsv',J/'audit.json',J/'unresolved-geography-32.tsv',R/'livs-pre2-world-reference-r01/source/country.csv',R/'livs-pre2-world-reference-r01/source/content-country.csv',R/'livs-pre2-world-reference-r01/source/hub.csv',G/'source/conditions.csv']
manifest={str(x.relative_to(R)):{'sha256':sha(x),'bytes':x.stat().st_size} for x in sorted(refs)}
(P/'source-manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False))
summary={'old_individuals':37,'R02_C2_individuals_preserved':42,'R03_C3_individuals_preserved':45,'R04_individuals_preserved':28,'new_island_individuals':25,'total_individual_candidates':177,'remaining_survey_only':0,'old_country_events_preserved':111,'R02_events_preserved':126,'R03_events_preserved':135,'R04_events_preserved':84,'new_island_country_events':75,'country_events_total':531,'world_region_events_preserved':95,'year_interval_rows':626,'festival_candidate_records_R02_R03_R04_R05':140,'festival_7year_arithmetic_rows':980,'language_named_drafts_old':35,'language_named_drafts_R02_R03_R04':115,'language_named_drafts_new':25,'language_names_total':175,'remaining_language_name_unassigned':2,'geo_potential_conflicts':geo_warnings,'previous_115_exact_cards_preserved':115,'previous_345_exact_events_preserved':345,'previous_805_exact_festival_occurrences_preserved':805,'old_year_intervals_exact_preserved':551,'prior_index_unchanged_except_new_draft_status_language':True,'political_ancestry_confirmed':0,'formal_country_histories':0,'actual_new_institution_verified':0,'ratified_orgs_created':0,'actual_capacities_verified':0,'production_authorization':False,'source_files':len(refs)}
(P/'audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(json.dumps(summary,ensure_ascii=False,indent=2))
