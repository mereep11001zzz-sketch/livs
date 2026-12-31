from pathlib import Path
import csv,json,collections as C,hashlib,datetime,calendar,numpy as np
base=Path(__file__).resolve().parent.parent; out=Path(__file__).resolve().parent
r1=base/'livs-history-society-r01'; r5=base/'livs-history-society-r05'; w=base/'livs-world-chronology-r02'; ref=base/'livs-pre2-world-reference-r01/source'
used=set()
def read(p):
 used.add(p); return p.read_text(encoding='utf-8-sig')
def tab(p,sep='\t'):return list(csv.DictReader(read(p).splitlines(),delimiter=sep))
def jl(p):return [json.loads(l) for l in read(p).splitlines() if l.strip()]
def js(p):return json.loads(read(p))
def index(rows,key):
 assert len(rows)==len({r[key] for r in rows}),key
 return {r[key]:r for r in rows}
def save(name,rows):
 assert rows
 with (out/name).open('w',encoding='utf-8',newline='') as f:
  z=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');z.writeheader();z.writerows(rows)
def dump(name,x):(out/name).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
ds=index([x for p in sorted(r1.glob('country-dossier-*.jsonl')) for x in jl(p)],'country_id')
ix=index(tab(r5/'all-177-index.tsv'),'country_id'); geo=index(tab(r5/'geo-177-crosswalk.tsv'),'country_id'); country=index(tab(ref/'country.csv',','),'country_id')
cards=index(tab(r5/'combined-country-drafts-140.tsv'),'country_id')
old=[x for p in sorted(r1.glob('individual-history-drafts-*.jsonl')) for x in jl(p)]; new=jl(r5/'combined-history-420.jsonl'); world=js(w/'events-extended.json'); years=index(tab(r5/'history-365-year-intervals.tsv'),'event_id')
hub=index(tab(ref/'hub.csv',','),'hub_id'); fest=tab(r5/'festival-7year-980.tsv'); oldorg=index(tab(r1/'source/international.tsv'),'country_id')
assert set(ds)==set(ix)==set(geo)==set(country) and len(ds)==177
assert len(old)==111 and len(new)==420 and len(world)==95 and len(years)==626
checks=[]; issues=[]
def check(name,passed,total,meaning):checks.append(dict(test=name,pass_count=passed,total=total,status='PASS' if passed==total else 'REVIEW',scope=meaning))
def issue(id,area,priority,obs,next):issues.append(dict(country_id=id,area=area,priority=priority,observation=obs,next_required=next))
standard=js(base/'livs-time-adopted-r01/standard.json')
assert standard['year_days']==365 and standard['real_minutes_per_world_day']==185
check('country_identity_and_grid',sum(ix[c]['name']==ds[c]['name']==geo[c]['LIVS_name']==country[c]['name_ja_candidate'] and int(geo[c]['stable_grid_index'])==ds[c]['grid_index']==int(country[c]['stable_grid_index']) for c in ds),177,'candidate identity only')
check('population_P0_and_urban',sum(int(ix[c]['population_P0'])==ds[c]['population_P0']==int(country[c]['migration_candidate_total']) and ds[c]['urban_P0']==int(country[c]['migration_candidate_urban']) for c in ds),177,'P0 compared with W130 migration candidate, not census')
check('policy_index_preserved',sum(ix[c]['government']==ds[c]['governance_form'] and ix[c]['territory']==ds[c]['territorial_form'] and ix[c]['currency_code']==ds[c]['currency']['code'] for c in ds),177,'same candidate profiles')
check('new_cards_policy_preserved',sum(all(cards[c][k]==ds[c][v] for k,v in [('government','governance_form'),('territory','territorial_form'),('land','land_label')]) and cards[c]['currency_code']==ds[c]['currency']['code'] and all(cards[c][k]==ds[c]['service_labels'][k] for k in ['health','education','pension','unemployment']) and cards[c]['tax']==ds[c]['fiscal']['tax_label'] and cards[c]['local']==ds[c]['fiscal']['local_label'] and cards[c]['justice']==ds[c]['justice']['court_label'] for c in cards),140,'policy labels only')
# original raster lookup, zero-based cell index
p=r5/'geo-source/territory.npz';used.add(p); grid=np.load(p)['territorial_index_candidate'].ravel()
counts=C.Counter(map(int,grid)); check('territorial_cell_count',sum(counts[ds[c]['grid_index']]==int(geo[c]['country_cells'])==int(country[c]['w108_land_cells_candidate']) for c in ds),177,'candidate W108 counts')
hubrows=[]
for h in hub.values():
 actual=int(grid[int(h['W105_cell_id'])]); hubrows.append(dict(hub_id=h['hub_id'],country_id=h['country_id'],cell=h['W105_cell_id'],expected=h['stable_grid_index'],actual=actual,match=actual==int(h['stable_grid_index']),actual_center_adopted=h['actual_center_adopted']))
save('hub-country-check.tsv',hubrows);check('hub_country_grid',sum(x['match'] for x in hubrows),len(hubrows),'W105 candidate point on own territory')
seat=[d for d in ds.values() if d['government_seat_old_id']]
check('seat_id_references',sum(d['government_seat_old_id'] in hub and hub[d['government_seat_old_id']]['country_id']==d['country_id'] for d in seat),len(seat),'only records with existing candidate seat IDs')
# causal graph and intervals
events={}
for e in old+new+world:
 id=e['event_id'];assert id not in events
 if 'relative_year_range' in e: a,b=e['relative_year_range'];par=e['candidate_parent_ids'];source='country_R01_range'
 elif 'relative_year_candidate' in e:a=b=e['relative_year_candidate'];par=e['parents'];source='country_R02_R05_year'
 else:a=b=e['time_relative_world_year'];par=e['parents'];source='world_R02'
 events[id]=(e,a,b,par,source)
def yearlabel(v):
 k=2301+v
 return f'環暦{k}年' if k>0 else f'環暦前{1-k}年'
def label_range(a,b):return yearlabel(a) if a==b else None
per=C.Counter(); edges=[];intervals=[]; evby=C.defaultdict(list)
for id,(e,a,b,pars,src) in events.items():
 y=years[id]; ok=(int(y['relative_year_start'])==a and int(y['relative_year_end_inclusive'])==b and int(y['world_day_start'])==a*365 and int(y['world_day_end_exclusive'])==(b+1)*365 and not y['month'] and not y['day'] and y['formal']=='False' and (a!=b or y['year_label']==yearlabel(a)))
 intervals.append(dict(event_id=id,source=src,country_id=e.get('country_id',''),start=a,end=b,interval_check=ok,parent_count=len(pars),adoption='candidate'))
 if e.get('country_id'):evby[e['country_id']].append((id,e,a,b,src))
 for par in pars:
  if par not in events:st='missing_parent'
  else:
   _,pa,pb,_,_=events[par];st='strict_order' if pb<a else 'same_year_unresolved' if a==b==pa==pb else 'impossible_order' if pa>b else 'overlap_unresolved'
  edges.append(dict(parent=par,child=id,status=st));per[st]+=1
visited=set();active=set()
def visit(k):
 if k in active:return False
 if k in visited:return True
 active.add(k)
 for p in events[k][3]:
  if p not in events or not visit(p):return False
 active.remove(k);visited.add(k);return True
acyclic=all(visit(k) for k in events)
check('event_intervals_365',sum(x['interval_check'] for x in intervals),626,'year intervals only; no actual dates')
check('country_three_milestone_coverage',sum(len(evby[c])==3 for c in ds),177,'3 narrative candidates per country')
check('causal_parent_reference',len(edges)-per['missing_parent'],len(edges),'references resolve')
check('causal_acyclic',int(acyclic),1,'graph acyclic only')
check('causal_strict_order',per['strict_order'],len(edges),'same-year/overlap needs resolution, not necessarily contradictions')
save('event-audit.tsv',intervals);save('causal-edges.tsv',edges)
# festivals, fixed no leap, Monday tentative
days=[31,28,31,30,31,30,31,31,30,31,30,31]
freq=C.Counter();festivalchecks=[]
for f in fest:
 c=f['country_id']; y,m,d=map(int,(f['year'],f['month'],f['day'])); start=(y-2301)*365+sum(days[:m-1])+d-1; dur=int(f['duration_world_days'])
 ok=1<=m<=12 and 1<=d<=days[m-1] and int(f['world_day_index'])==start and f['weekday_if_RE2301_Mon']=='月火水木金土日'[start%7] and int(f['real_running_minutes'])==dur*185 and (m,d,dur)==tuple(int(cards[c][k]) for k in ['festival_month','festival_day','festival_duration_days'])
 freq[c]+=1;festivalchecks.append(dict(occurrence_id=f['occurrence_id'],country_id=c,calendar_check=ok))
check('festival_occurrences',sum(x['calendar_check'] for x in festivalchecks),980,'proposed date recurrence only, no actual festival')
check('festival_7_year_coverage',sum(freq[c]==7 for c in cards),140,'not a public holiday')
save('festival-check.tsv',festivalchecks)
# lexical screening: deliberately non-exhaustive, candidate references, not absence proof
keywords={'governance_law':'議会 憲章 憲法 法律 自治 制度 条例 政府 裁判'.split(),'trade_industry':'市場 貿易 交易 商工 商人 物流 産業 工場 港 農業'.split(),'infrastructure_environment':'水路 道路 鉄道 水利 防潮 農地 森林 災害 環境'.split(),'education_knowledge':'学校 教育 大学 教師 学び 研究 図書'.split(),'family_rights':'家族 婚姻 相続 子ども 児童 人権 市民権 平等'.split(),'arts_sports':'音楽 歌 芸術 文学 演劇 絵画 競技 スポーツ'.split(),'religion_belief':'宗教 信仰 寺院 神殿 礼拝 祭祀'.split()}
lex=[];lc=C.Counter()
for c in sorted(ds):
 txt=' '.join(e.get('event',e.get('description','')) for _,e,_,_,_ in evby[c])
 row={'country_id':c}
 for cat,terms in keywords.items():
  matched=[t for t in terms if t in txt];row[cat]=';'.join(matched);lc[cat]+=bool(matched)
 lex.append(row)
save('history-theme-screen.tsv',lex)
# domains evidence: C=candidate, U=missing explicit record, R=requires consistency review. No adopted values.
domains={
 '01_identity':'ID/territory candidate record','02_physical_geography':'W108 physical candidate','03_population':'P0 allocation candidate','04_capital':'seat candidate ID and hub','05_chronology':'3 milestones','06_founding':'dated founding + predecessor + actors + ratified authority','07_border_history':'dated border versions and sovereignty','08_constitution':'governance and territorial form','09_elections':'participation and executive templates','10_citizenship_family':'full citizenship/family/age/rights law','11_health':'health profile','12_education':'education profile','13_pension':'pension profile','14_employment':'unemployment profile','15_tax_finance':'tax and local profile','16_justice':'court and safety profiles','17_property':'land profile','18_currency':'currency ID/code','19_international':'invitation profiles','20_trade_routes':'verified historical bilateral route/treaty records','21_language_name':'language seed name','22_language_family':'family hypothesis','23_language_usage':'speaker distribution, literacy, dialect, grammar','24_faith':'faith traditions records','25_culture':'one event/concept','26_festival_calendar':'event month/day candidate','27_actual_venue':'venue ID/organizer/capacity','28_industry_supply':'industry candidate; capacity separate','29_legal_effect':'enacted laws with effective dates and actual service/fiscal capacity','30_regional_affiliation':'original continent label, not forum/legal membership'}
matrix=[]; summary=[];long=[]
for c in sorted(ds):
 d=ds[c];i=ix[c];g=geo[c];ca=cards.get(c,{}); hcs=[h for h in hub.values() if h['country_id']==c]
 v={
 '01_identity':'C','02_physical_geography':'C','03_population':'C','04_capital':'C' if d['government_seat_old_id'] else 'U',
 '05_chronology':'C','06_founding':'U','07_border_history':'U','08_constitution':'C' if d['governance_form_id'] else 'U',
 '09_elections':'C' if d['participation_candidate'] else 'U','10_citizenship_family':'U',
 '11_health':'C' if d['services'].get('health') else 'U','12_education':'C' if d['services'].get('education') else 'U',
 '13_pension':'C' if d['services'].get('pension') else 'U','14_employment':'C' if d['services'].get('unemployment') else 'U',
 '15_tax_finance':'C' if d['fiscal'].get('tax') and d['fiscal'].get('local') else 'U','16_justice':'C' if d['justice'].get('safety') and d['justice'].get('court') else 'U',
 '17_property':'C' if d['land_profile'] else 'U','18_currency':'C' if d['currency']['code'] else 'U',
 '19_international':'C' if d['international_candidate'] else 'U','20_trade_routes':'U',
 '21_language_name':'C' if i['language_name_candidate'] else 'U','22_language_family':'C' if i['language_family_candidate'] else 'U',
 '23_language_usage':'U','24_faith':'U','25_culture':'C' if ca.get('festival_candidate') or d['culture_draft_idea'] else 'U',
 '26_festival_calendar':'C' if ca.get('festival_month') else 'U','27_actual_venue':'U','28_industry_supply':'C' if (ca.get('industry_source') or d['industry_survey']) else 'U',
 '29_legal_effect':'U','30_regional_affiliation':'C' if i['continent'] else 'U'}
 assert set(v)==set(domains)
 if i['continent'] not in [f'C{k}{suffix}' for k in range(1,8) for suffix in ['', '島嶼']]: v['30_regional_affiliation']='U'
 matrix.append({'country_id':c,'name':i['name'],'history_source':i['current_history_status'],'candidate_count':sum(x=='C' for x in v.values()),'missing_count':sum(x=='U' for x in v.values()),**v})
 for k,z in v.items():long.append(dict(country_id=c,domain=k,status=z,criterion=domains[k],formal='False'))
 if not d['government_seat_old_id']:issue(c,'capital','P1','seat name only; no hub','keep name; locate candidate center and verify capacity')
 if not i['language_name_candidate']:issue(c,'language','P2','name missing','create original language candidate without false ancestry')
 if v['30_regional_affiliation']=='U':issue(c,'geography','P1','no original continent label','separate physical region, forum and sovereign status')
 if not d['international_candidate']:issue(c,'international','P1','no invitation profile','draft institutional participation separately from ratification')
 if not ca:issue(c,'culture_calendar','P3','culture concept only; no month/day recurrence','draft date, venue, organizer, regional season')
for x in tab(r5/'geography-conflicts.tsv'):issue(x['country_id'],'coast','P1','legacy coastal-industry premise needs physical review','fine map/river/water and route evidence; no port assumed')
for k,name in domains.items():
 count=C.Counter(r[k] for r in matrix);summary.append(dict(domain=k,criterion=name,candidate=count['C'],missing=count['U'],formal_adopted=0))
save('country-domain-matrix.tsv',matrix);save('country-domain-long.tsv',long);save('domain-summary.tsv',summary);save('specific-gaps.tsv',issues)
# compare governance/fiscal/justice/services legacy entries by original ID as applicable
for filename,keys in [('govern.tsv',{'constitutional_form_id':lambda d:d['governance_form_id'],'territorial_form_id':lambda d:d['territorial_form_id'],'government_seat_id':lambda d:d['government_seat_old_id']}),('fiscal.tsv',{'tax_profile':lambda d:d['fiscal']['tax'],'local_profile':lambda d:d['fiscal']['local']}),('justice.tsv',{'public_safety_profile':lambda d:d['justice']['safety'],'court_profile':lambda d:d['justice']['court']}),('services.tsv',{k+'_policy':(lambda d,k=k:d['services'][k]) for k in ['health','education','pension','unemployment']})]:
 rows=tab(r1/'source'/filename);check('legacy_'+filename,sum(all(x[k]==fn(ds[x['country_id']]) for k,fn in keys.items()) for x in rows),len(rows),'original policy codes preserved')
check('international_candidate_legacy',sum(all(d['international_candidate'].get('IO%02d'%j)==oldorg[c]['IO%02d'%j] for j in range(1,8)) for c,d in ds.items() if c in oldorg),len(oldorg),'invitation status only')
check('formal_status_not_promoted',sum(not d['formal_history'] and not d['formal_country'] and not d['actual_institution_ids'] and not d['ratified_orgs'] for d in ds.values()),177,'no adoption asserted')
# shared currency identity is not a collision, but needs ratification and monetary authority
currency_groups=C.defaultdict(list)
for c,d in ds.items():currency_groups[d['currency']['code']].append(d)
currency_rows=[]
for code,group in sorted(currency_groups.items()):
 same=len({(d['currency']['id'],d['currency']['name']) for d in group})==1
 coherent=same and (len(group)==1 or all(d['currency']['shared'] for d in group))
 currency_rows.append(dict(code=code,currency_id=group[0]['currency']['id'],countries=';'.join(sorted(d['country_id'] for d in group)),count=len(group),shared=group[0]['currency']['shared'],identity_coherent=coherent,authority_adopted=False))
save('currency-group-audit.tsv',currency_rows)
check('currency_code_identity',sum(x['identity_coherent'] for x in currency_rows),len(currency_rows),'duplicate shared codes are coherent, not proof of adopted unions')
# 17 civilization-context regions: connectivity tests distinguish draft graph and assumed bridges.
regions=tab(w/'regional-ledger.tsv'); ex=tab(w/'exchange-ledger.tsv'); br=tab(w/'bridge-drafts.tsv')
region_ids=set(x['region_id'] for x in regions) if 'region_id' in regions[0] else set(x['id'] for x in regions)
def groups(pairs):
 graph={k:set() for k in region_ids}
 for a,b in pairs:
  graph[a].add(b);graph[b].add(a)
 seen=set();result=[]
 for k in sorted(graph):
  if k in seen:continue
  stack=[k]; group=set()
  while stack:
   a=stack.pop()
   if a in group:continue
   group.add(a);stack.extend(graph[a]-group)
  seen|=group;result.append(sorted(group))
 return result
legacy_pairs=[(x['from_region'],x['to_region']) for x in ex]
legacy_groups=groups(legacy_pairs);hyp_groups=groups(legacy_pairs+[(x['from'],x['to']) for x in br])
check('world_exchange_graph_context',int(len(region_ids)==17 and len(legacy_groups)==3 and len(hyp_groups)==1),1,'proposed links not navigability / ratification')
# dates spread in individual proposed-year histories
yearbands=[]
for suffix in ['01','02','03']:
 vals=[e['relative_year_candidate']+2301 for e in new if e['event_id'].endswith(suffix)]
 yearbands.append(dict(milestone=suffix,count=len(vals),first_year=min(vals),last_year=max(vals),distinct_years=len(set(vals))))
save('country-year-spread.tsv',yearbands)
# Original archived files must still match known R05 manifests for intersecting inputs.
prior=js(r5/'source-manifest.json')
manifest_checks=[]
for path in sorted(used):
 k=str(path.relative_to(base))
 if k in prior:manifest_checks.append(hashlib.sha256(path.read_bytes()).hexdigest()==prior[k]['sha256'])
check('prior_R05_input_hashes',sum(manifest_checks),len(manifest_checks),'intersection with original R05 manifest')
save('structural-checks.tsv',checks)
report={'countries':len(ds),'events':len(events),'country_event_count':len(old)+len(new),'country_events_range':len(old),'country_events_year':len(new),'world_events':len(world),'causal_edges':dict(per),'acyclic':acyclic,'country_to_world_parent_edges':sum(events[x['child']][4].startswith('country') and x['parent'] in events and events[x['parent']][4]=='world_R02' for x in edges),'cross_country_parent_edges':sum(bool(events[x['child']][0].get('country_id') and events[x['parent']][0].get('country_id') and events[x['child']][0]['country_id']!=events[x['parent']][0]['country_id']) for x in edges),'world_exchange_components':legacy_groups,'world_exchange_components_with_hypotheses':hyp_groups,'country_year_spread':yearbands,'currency_unique_codes':len(currency_rows),'currency_shared_groups':[x for x in currency_rows if x['count']>1],'population_P0':sum(d['population_P0'] for d in ds.values()),'urban_P0':sum(d['urban_P0'] for d in ds.values()),'hub_count':len(hub),'seat_ids':len(seat),'no_hub_countries':[c for c in ds if not any(h['country_id']==c for h in hub.values())],'festival_occurrences':len(fest),'named_languages':sum(bool(x['language_name_candidate']) for x in ix.values()),'language_family_candidates':sum(bool(x['language_family_candidate']) for x in ix.values()),'language_duplicate_names':{k:v for k,v in C.Counter(x['language_name_candidate'] for x in ix.values() if x['language_name_candidate']).items() if v>1},'currency_duplicate_codes':{k:v for k,v in C.Counter(d['currency']['code'] for d in ds.values()).items() if v>1},'theme_keyword_country_counts':dict(lc),'theme_keywords':keywords,'matrix_cells':177*len(domains),'domain_summary':summary,'specific_gap_rows':len(issues),'formal_histories':0,'formal_institutions':0,'ratified_orgs':0,'production_authorization':False,'checks':checks}
dump('audit.json',report)
dump('source-hashes.json',{str(p.relative_to(base)):{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in sorted(used)})
print(json.dumps({k:v for k,v in report.items() if k not in ['domain_summary','theme_keywords','checks']},ensure_ascii=False,indent=2));print(*checks,sep='\n')
