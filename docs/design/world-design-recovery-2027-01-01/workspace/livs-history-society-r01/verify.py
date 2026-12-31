import csv,json,gzip,glob,hashlib,pathlib,collections
P=pathlib.Path(__file__).resolve().parent;Q=P.parent/'livs-country-specific-r01'
def read(f):return list(csv.DictReader(open(f,encoding='utf-8-sig'),delimiter='\t'))
def rows(globpat):return [r for f in sorted(P.glob(globpat)) for r in read(f)]
def jsonls(globpat):return [json.loads(l) for f in sorted(P.glob(globpat)) for l in f.read_text().splitlines()]
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
checks={}
src=json.loads((P/'source-index.json').read_text())
for d in src:
 f=pathlib.Path(d['local']);b=f.read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==d['blob'] and sha(f)==d['sha256']
checks['pinned_source_git_blob_exact']=len(src)
w=json.load(gzip.open(P/'source/w101ledger.json.gz','rt'));old={r['country_id']:r for r in w['rows']}
C={r['country_id']:r for r in jsonls('country-dossier-*.jsonl')};T={r['country_id']:r for r in rows('country-society-*.tsv')}
assert len(C)==len(T)==177 and C.keys()==T.keys() and all(not r['formal_country'] and not r['formal_history'] and not r['seat_location_actual'] for r in C.values())
checks['unique_country_join']=len(C)
for cid,r in old.items():
 z=C[cid];i=r['institutions']
 assert z['name']==r['name']['display_ja']
 assert z['governance_form_id']==i['constitutional_form_candidate'] and z['territorial_form_id']==i['territorial_form_candidate']
 assert z['services']==i['service_policy_candidate']
 assert z['fiscal']['tax']==i['fiscal_candidate']['tax'] and z['fiscal']['local']==i['fiscal_candidate']['local']
 assert z['justice']['safety']==i['justice_candidate']['public_safety'] and z['justice']['court']==i['justice_candidate']['court']
 assert z['currency']==i['currency_candidate'] and z['land_profile']==i['land_rights_candidate'] and z['government_seat_old_id']==i['government_seat_candidate']
 assert z['international_candidate']==i['international_interest_candidate'] and z['ratified_orgs']==[]
 assert z['nearest_history_survey']==r['history_culture']['nearest_history_survey'] and z['nearest_semantics']=='context_not_ancestry'
checks['preserved_legacy_institution_profiles']=len(old)
for key in ['population_P0','population_P1_diagnostic']:assert sum(z[key] for z in C.values())==500_000_000
for key in ['urban_P0','urban_P1_diagnostic']:assert sum(z[key] for z in C.values())==350_000_000
checks['population_scenario_totals']=4
h=json.loads((P/'source/events.json').read_text());oldh={e['event_id']:e for e in h['events']+h['exchange_events']};newh={x['event_id']:x for x in read(P/'world-history-ring-years.tsv')};assert set(newh)-set(oldh)=={'CAL-DRAFT-2221'}
for k,e in oldh.items():
 t=newh[k];y=e['time_relative_world_year'];a=2301+y;back=int(t['ring_year'][2:])-2301 if t['ring_year'].startswith('RE') else 1-int(t['ring_year'][3:])-2301
 assert back==y and int(t['year_start_world_day_relative'])==56*y and int(t['year_end_exclusive_world_day_relative'])==56*(y+1)
 assert t['month']==t['day']=='' and t['formal']=='False' and all(oldh[q]['time_relative_world_year']<=y for q in e['parents'])
checks['historical_date_and_causal_order']=len(oldh)
n={e['event_id']:e for e in jsonls('individual-history-drafts-*.jsonl')};assert len(n)==111
for k,e in n.items():
 assert not e['formal'] and not e['verified'] and e['year_exact']==None and all(n[q]['relative_year_range'][1]<e['relative_year_range'][0] for q in e['candidate_parent_ids'])
 assert k in C[e['country_id']]['history_fictional_proposal_ids']
checks['authored_event_order_and_unadopted']=len(n)
assert len([r for r in C.values() if r['history_culture_scope']=='individually_authored_country_draft'])==37
new=set(C)-set(old);codes={C[k]['currency']['code'] for k in new};assert len(new)==len(codes)==5 and not codes.intersection({r['institutions']['currency_candidate']['code'] for r in old.values()})
assert all(not C[k]['government_seat_old_id'] and C[k]['actual_supply_capacity']==None and C[k]['ratified_orgs']==[] for k in new)
checks['new_5_codes_and_location_unknown']=len(new)
checks['formal_history_or_capacity_verified']=0
(P/'verification.json').write_text(json.dumps(checks,indent=2))
print(checks)
