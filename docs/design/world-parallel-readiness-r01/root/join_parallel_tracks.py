"""Independent cross-track join from stored design evidence (no actual generation)."""
from pathlib import Path
import csv,json,collections,hashlib,math
from admission_contract import request,admit
P=Path(__file__).parent;C=P.parent/'climate';S=P.parent/'supply';R=P.parent/'representative'
def js(p):return json.load(open(p))
def tsv(p):return list(csv.DictReader(open(p),delimiter='\t'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ch=js(C/'F06-NATURAL-HANDOFF.json');sh=js(S/'SUPPLY-HANDOFF.json');crows=tsv(C/'results/country-month-handoff.tsv');srows=tsv(S/'country-dependency-177.tsv')
assert ch['contract_id']==sh['upstream_contract']
assert sh['identity_and_time']['geography_version']==ch['geography']['geography_version']
assert sh['identity_and_time']['geography_sha256']==ch['geography']['geography_sha256']
assert sh['identity_and_time']['drainage_sha256']==ch['geography']['drainage_sha256']
assert sh['identity_and_time']['month_days']==ch['calendar']['month_days']
assert sh['identity_and_time']['real_seconds_per_world_day']==ch['calendar']['real_seconds_per_world_day']
assert sh['identity_and_time']['world_seconds_per_day']==ch['calendar']['world_seconds_per_day']
country=collections.defaultdict(list)
for r in crows:country[r['country_id']].append(r)
assert len(country)==len(srows)==177
assert set(country)=={r['country_id'] for r in srows}
out=[]
for r in srows:
 c=country[r['country_id']];ids={x['stable_grid_index'] for x in c};assert len(c)==12 and len(ids)==1
 assert all(x['allow_as_supply']=='False' and x['actual_climate_or_supply']=='False' for x in c)
 assert r['qualified_forcing_rows']=='0' and r['actual_supply']=='False' and r['F06_qualified_forcing']=='BLOCKED'
 out.append({'country_id':r['country_id'],'stable_grid_index':next(iter(ids)),'geography_version':ch['geography']['geography_version'],'run_id':ch['baseline']['climate_run_id'],'world_year_relative_months':12,'P0_population_design':int(r['P0_W130_population']),'P1_population_sensitivity_only':int(r['P1_population_alternative']),'qualified_F06_rows':0,'actual_F10_receipts':0,'join_status':'DESIGN_IDENTITY_ONLY; NO_F06_FORCING_OR_F10_DELIVERY'})
assert sum(r['P0_population_design'] for r in out)==sum(r['P1_population_sensitivity_only'] for r in out)==500000000
assert sum(int(r['P0_urban']) for r in srows)==350000000
n08=next(r for r in out if r['country_id']=='N08');assert n08['P0_population_design']==6404209 and 120000+6284209==n08['P0_population_design']
(P/'COUNTRY-TRACK-JOIN.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
# Representative bridge: exact W133 source, candidate heights retained, distinct variant+object IDs,
# closed synthetic transaction deliberately not treated as actual life record.
sources=js(R/'source-hashes.json')
for src in sources:assert sha(R/src['local'])==src['sha256']
w=next(x for x in sources if x['local']=='source/source/w133-dining.md')
q={(w['commit'],w['path'],w['sha256'])};cand=js(R/'candidate-input.json');tx=js(R/'transaction-evidence.json')
assert cand['stage']=='design_only_not_adopted' and tx['scope'].startswith('synthetic-only')
assert len(tx['positive_terminal_state']['consumed'])==3
seen=set();rep=[]
def test_obj(vid,oid,kind,value):
 assert oid not in seen;seen.add(oid)
 key=[vid,oid,'W133-artificial-envelope']
 e=dict(kind=kind,record_key=key,source_commit=w['commit'],source_path=w['path'],source_sha256=w['sha256'],status='design_candidate',aggregation='fixed_dimension',interval=None,value=value,unit='m',missing_reason=None,version_key='FX16-R01:'+vid,world_binding=None)
 a=admit(e,request(e,'representative_design'),q,{})
 b=admit(e,request(e,'actual_life'),q,{})
 assert a=='DESIGN_FIXTURE_ONLY' and b=='NOT_QUALIFIED'
 rep.append({'variant':vid,'candidate_id':oid,'kind':kind,'value_m':value,'design_admission':a,'actual_life_admission':b})
heights={'P1700':.44,'P1800':.48,'C10-hypothetical':.35}
for v in cand['variants']:
 assert v['actual_body_pose_verified']==False and v['actual_structural_strength_verified']==False
 assert v['table_height_m']==.7
 test_obj(v['variant_id'],v['table_entity_id'],'table_height',v['table_height_m'])
 assert len(v['seats'])==3
 for s in v['seats']:
  assert s['settings']['seat']==heights[s['hypothetical_profile_id']]
  test_obj(v['variant_id'],s['entity_id'],'seat_height',s['settings']['seat'])
summary={'scope':'design-only cross-track identity/version/period and candidate admission','country_identity_joins':len(out),'country_month_identity_joins':len(crows),'P0_total':sum(r['P0_population_design'] for r in out),'P1_total_separate':sum(r['P1_population_sensitivity_only'] for r in out),'P0_urban':350000000,'N08_subregion_not_additive':120000,'verified_representative_source_count':len(sources),'representative_candidate_objects':len(rep),'representative_variants':len(cand['variants']),'representative_candidate_evidence':rep,'synthetic_meals_consumed':len(tx['positive_terminal_state']['consumed']),'actual_meals_verified':0,'actual_supply_receipts':0,'qualified_F06_rows':0,'new_runtime_authorization':False,'track_hashes':{str(p.relative_to(P.parent)):sha(p) for p in [C/'F06-NATURAL-HANDOFF.json',C/'results/country-month-handoff.tsv',S/'SUPPLY-HANDOFF.json',S/'country-dependency-177.tsv',R/'source-hashes.json',R/'candidate-input.json',R/'transaction-evidence.json']}}
(P/'PARALLEL-JOIN-RESULTS.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');print(json.dumps(summary,ensure_ascii=False,indent=2))
