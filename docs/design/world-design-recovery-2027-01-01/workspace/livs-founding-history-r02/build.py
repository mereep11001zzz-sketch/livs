from pathlib import Path
import csv,json,hashlib,collections as C
p=Path(__file__).resolve().parent;b=p.parent;r1=b/'livs-founding-history-r01';r5=b/'livs-history-society-r05';used=set()
def tab(f):
 used.add(f);return list(csv.DictReader(f.read_text(encoding='utf-8-sig').splitlines(),delimiter='\t'))
def load(f):used.add(f);return json.loads(f.read_text())
def idx(rows,k):assert len(rows)==len({x[k] for x in rows});return {x[k]:x for x in rows}
def save(f,rows):
 assert rows
 with (p/f).open('w',encoding='utf-8',newline='') as s:
  w=csv.DictWriter(s,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def dump(n,x):(p/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
prev=idx(tab(r1/'founding-177-proposals.tsv'),'country_id')
chron=idx(tab(r1/'chronology-check.tsv'),'country_id')
auth=idx(tab(p/'authored-177.tsv'),'country_id')
prec=idx(tab(p/'precursor-84-years.tsv'),'country_id');assert set(prec)=={c for c,x in auth.items() if x['class']=='A'}
geo=idx(tab(r5/'all-177-index.tsv'),'country_id')
context=tab(r1/'historical-context-links.tsv')
joint=tab(r1/'bilateral-event-15-drafts.tsv')
standard=load(b/'livs-time-adopted-r01/standard.json')
assert set(prev)==set(chron)==set(auth)==set(geo) and len(auth)==177 and standard['year_days']==365
assert len({x['predecessor_name'] for x in auth.values()})==177
def interval(y):return ((y-2301)*365,(y-2301+1)*365)
polities=[];stateversions=[];events=[];records=[];succ=[];areas=[];test=[];precursor_events=[]
for c,x in sorted(auth.items()):
 q=prev[c];z=chron[c];assert q['name']==geo[c]['name']
 a=x['class']=='A';trans=int(q['proposed_transition_year']);found=trans if a else int(x['earlier_foundation_year'])
 assert int(z['early_end'])<found-2301<=trans-2301<int(z['modern_start'])
 assert (a and found==trans) or (not a and found<trans)
 sid='STATE-'+c;preid='PREP-'+c if a else sid
 eid=q['proposed_transition_event_id'] if a else c+'-FOUND-DRAFT'
 rev=q['proposed_transition_event_id']
 pre_year=int(prec[c]['precursor_year']) if a else found
 pre_event=c+'-PREP-DRAFT' if a else eid
 assert int(z['early_end'])<pre_year-2301<=found-2301
 if a:assert pre_year<found
 # A prior alliance may include independent members; this ID is only a proposed political grouping, not proof of sovereign state.
 polities.append(dict(country_id=c,predecessor_candidate_id=preid,predecessor_name=x['predecessor_name'],predecessor_kind=x['predecessor_kind'],identity_relation='separate_candidate_grouping' if a else 'same_state_prior_version',prior_sovereignty_established=False,context_source=q['predecessor_context_record'],context_anchor=q['predecessor_context'],proposed_actor=x['founder_or_reform_actor'],start_year_candidate=pre_year,start_event_candidate=pre_event,end_year_candidate='',historic_territory_id='',status='original_design_candidate'))
 # Two states cannot have same ID retrospectively; historical jurisdiction remains unknown.
 records.append(dict(country_id=c,name=q['name'],choice=x['class'],choice_ja='新国家成立案' if a else '既存国家改革案',proposed_foundation_year=found,proposed_regime_transition_year=trans,predecessor_name=x['predecessor_name'],predecessor_kind=x['predecessor_kind'],predecessor_year_candidate=pre_year,predecessor_start_event_candidate=pre_event,predecessor_entity_candidate=preid,current_state_id=sid,foundation_event_candidate=eid,regime_event_candidate=rev,source_transition=q['proposed_transition_event_id'],formation_actor_candidate=x['founder_or_reform_actor'],decision_reason=x['transition_specific_reason'],formation_condition='当事者の成立文書、参加意思、権限移行、当時領域版、成立日精度',current_regime=q['government'],current_territorial_form=q['territory'],current_geo_ref=q['present_territory_ref'],history_context=q['predecessor_context_record'],prior_date_window='year_only; day_of_effect_unknown',formal=False))
 def event(id,kind,y,pre,succid,note,source):
  st,en=interval(y);return dict(event_id=id,country_id=c,event_kind=kind,year_candidate=y,start_world_day=st,end_world_day_exclusive=en,effective_day='',pre_state_candidate=pre,post_state_candidate=succid,source=source,actor=x['founder_or_reform_actor'],description=note,formal=False)
 if a:
  precursor_events.append(event(pre_event,'precursor_political_grouping_formation_option',pre_year,'',preid,prec[c]['precursor_formation_proposal'],q['predecessor_context_record']))
  events.append(event(eid,'new_state_formation_option',found,preid,sid,x['transition_specific_reason'],rev))
  start0,end0=interval(found);stateversions.append(dict(version_id=sid+'-V1',state_id=sid,country_id=c,version='current_regime_candidate',name=q['name'],start_event=eid,start_year=found,earliest_start_world_day=start0,latest_start_world_day_exclusive=end0,end_event='',end_year='',territory_version_id='',historical_effect_confirmed=False))
  succ.append(dict(country_id=c,event_id=eid,from_entity=preid,to_entity=sid,relation='proposed_limited_authority_delegation',predecessor_survival='unknown; continuation_or_dissolution_separate',asset_transfer='none_inferred',citizenship_transfer='none_inferred',treaty_transfer='none_inferred'))
 else:
  events.append(event(eid,'earlier_foundation_option',found,'',sid,x['predecessor_name']+' の成立案。先行生活圏から共通政治主体を形成する候補、発効文書と参加主体未決。',q['predecessor_context_record']))
  events.append(event(rev,'same_state_regime_reform_option',trans,sid,sid,x['transition_specific_reason'],rev))
  f0,f1=interval(found);t0,t1=interval(trans)
  stateversions.append(dict(version_id=sid+'-V0',state_id=sid,country_id=c,version='prior_regime_candidate',name=x['predecessor_name'],start_event=eid,start_year=found,earliest_start_world_day=f0,latest_start_world_day_exclusive=f1,end_event=rev,end_year=trans,territory_version_id='',historical_effect_confirmed=False))
  stateversions.append(dict(version_id=sid+'-V1',state_id=sid,country_id=c,version='current_regime_candidate',name=q['name'],start_event=rev,start_year=trans,earliest_start_world_day=t0,latest_start_world_day_exclusive=t1,end_event='',end_year='',territory_version_id='',historical_effect_confirmed=False))
  succ.append(dict(country_id=c,event_id=rev,from_entity=sid,to_entity=sid,relation='same_state_regime_version_change',predecessor_survival='same_state_identity; previous_regime_ends',asset_transfer='none_inferred',citizenship_transfer='none_inferred',treaty_transfer='not_automatically_changed'))
 # historical area is not filled from current area. Current W108 reference only at the start design, no historical claim.
 areas.append(dict(country_id=c,state_id=sid,before_foundation_historic_shape='',foundation_historic_shape='',reform_historic_shape='',start_world_area_ref=q['present_territory_ref'],start_world_year=2301,start_world_area_status='preserved_W108_candidate',historical_shape_verified=False,automatic_backfill=False))
 # Check scenario window (not authoritative history). Full-year unknown effect means arbitrary date cannot be used.
 def version_at(y):
  if y<found:return 'not_yet_current_state_candidate'
  if y==found:return 'founding_year_transition_day_unknown'
  if not a and y<trans:return 'prior_regime_candidate'
  if not a and y==trans:return 'reform_year_transition_day_unknown'
  return 'current_regime_candidate'
 queries=[(found-1,'not_yet_current_state_candidate'),(found,'founding_year_transition_day_unknown'),(trans+1,'current_regime_candidate'),(2301,'current_regime_candidate')]
 if not a:queries.extend([(trans-1,'prior_regime_candidate' if trans-1>found else 'founding_year_transition_day_unknown'),(trans,'reform_year_transition_day_unknown')])
 for y,ex in queries:
  got=version_at(y);test.append(dict(country_id=c,query_year=y,expected=ex,actual=got,match=got==ex,scope='candidate scenario; not runtime jurisdiction'))
# No duplicates across new B foundation and 177 reused transition IDs; preserve every milestone.
ev=idx(events,'event_id');st=idx(stateversions,'version_id');pe=idx(precursor_events,'event_id');assert not set(pe)&set(ev);assert len(pe)==84
assert len(ev)==177+sum(x['class']=='B' for x in auth.values())
assert len(st)==len(ev)
assert set(x['regime_event_candidate'] for x in records)==set(q['proposed_transition_event_id'] for q in prev.values())
assert len(set(x['current_state_id'] for x in records))==177
assert all(x['match'] for x in test)
assert all(x['pre_state_candidate']!=x['post_state_candidate'] for x in events if x['event_kind']=='new_state_formation_option')
assert all(x['pre_state_candidate']==x['post_state_candidate'] for x in events if x['event_kind']=='same_state_regime_reform_option')
assert all(x['historic_territory_id']=='' for x in polities)
assert all(not x['automatic_backfill'] for x in areas)
lookup=idx(records,'country_id')
for j in joint:
 assert int(j['year'])>max(lookup[j['country_a']]['proposed_regime_transition_year'],lookup[j['country_b']]['proposed_regime_transition_year'])
jointchecks=[dict(event_id=j['event_id'],year=j['year'],country_a=j['country_a'],country_a_found=lookup[j['country_a']]['proposed_foundation_year'],country_b=j['country_b'],country_b_found=lookup[j['country_b']]['proposed_foundation_year'],potentially_after_both_foundations=True,ratification_inferred=False) for j in joint]
save('precursor-84-events.tsv',precursor_events);save('countries-177-lineage.tsv',records);save('predecessor-177-candidates.tsv',polities);save('event-candidates.tsv',events);save('state-version-candidates.tsv',stateversions);save('succession-177-candidates.tsv',succ);save('territorial-version-gap-177.tsv',areas);save('scenario-year-checks.tsv',test);save('bilateral-chronology-check.tsv',jointchecks)
counts=C.Counter(x['choice'] for x in records)
summary={'countries':len(records),'A_new_state_formation_proposals':counts['A'],'B_same_state_reform_proposals':counts['B'],'new_earlier_foundation_events':counts['B'],'existing_transition_records_reused':177,'current_state_event_candidates':len(events),'precursor_grouping_event_candidates':len(precursor_events),'candidate_events_total':len(events)+len(precursor_events),'candidate_state_versions':len(stateversions),'distinct_current_state_ids':177,'predecessor_grouping_or_prior_version_records':len(polities),'territorial_version_gap_records':len(areas),'historical_shapes_created':0,'candidate_year_scenario_checks':len(test),'candidate_year_scenario_matches':sum(x['match'] for x in test),'joint_event_year_checks':len(jointchecks),'joint_event_year_matches':len(jointchecks),'new_confirmed_causal_edges':0,'actual_foundations_adopted':0,'actual_regime_changes_adopted':0,'actual_treaty_rights_created':0,'production_authorization':False,'earliest_foundation_proposed':min(x['proposed_foundation_year'] for x in records),'latest_foundation_proposed':max(x['proposed_foundation_year'] for x in records)}
dump('audit.json',summary)
dump('source-hashes.json',{str(f.relative_to(b)):{'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'bytes':f.stat().st_size} for f in sorted(used)})
print(json.dumps(summary,ensure_ascii=False,indent=2))
