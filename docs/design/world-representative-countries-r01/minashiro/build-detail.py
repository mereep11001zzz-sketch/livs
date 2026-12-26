from pathlib import Path
import json,csv,hashlib
base=Path('/tmp/livs-w101-integration/country-source/docs/design')
target=Path(__file__).parent
w101=Path('/tmp/livs-w101-country/sample-N08.json')
baseline=json.loads(w101.read_text())
sources=json.loads(Path('/tmp/livs-w101-country/source-catalog.json').read_text())
load=lambda key:json.loads((base/Path(sources[key]['path']).relative_to('docs/design')).read_text())
def load_tsv(key):
 with (base/Path(sources[key]['path']).relative_to('docs/design')).open() as f:return list(csv.DictReader(f,delimiter='\t'))
def only(key):return next(x for x in load(key) if x.get('country_id',x.get('id'))=='N08')
hub_proposals={'N08-U01':('千凪','Chinagi','千凪圏','existing_W73'),'N08-U02':('北凪','Kitanagi','北凪圏','new_W102_proposal'),'N08-U03':('汐里','Shiosato','汐里圏','new_W102_proposal')}
hubs=[]
for r in load_tsv('hubs'):
 if r['country_id']!='N08':continue
 ja,en,region,status=hub_proposals[r['hub_id']]
 hubs.append({'source':r,'display_name_candidate':{'ja':ja,'en':en,'status':status},'living_region_label_candidate':region,'actual_island_id':None,'admin_boundary_id':None,'actual_facility_ids':None})
zones=[z for z in load('zones') if z['country_id']=='N08']
brands=[x for x in load('brands') if x['country_id']=='N08']
history=load('history')
hist=[r for r in history['events'] if r['region_id']=='CV17']
cal=[r for r in load('calendar')['historical_year_conversions'] if r['event_id'].startswith('CV17-')]
tr={}
for mode in ['road','sea','rail','air']:
 tr[mode]=[r for r in load(mode) if r.get('from_hub','').startswith('N08-') or r.get('to_hub','').startswith('N08-')]
 # keep keys from source but omit bulky path coordinate arrays; point back to W101 source
 tr[mode]=[{k:v for k,v in a.items() if k not in ('path_turn_cells','port_access_paths')} for a in tr[mode]]
proposal={
'candidate_schema':'WORLD102-N08-detail-v1','country_id':'N08','status':'design_draft_not_adopted_not_implemented','formal_name_candidate':{'ja':'ミナシロ立憲国','en':'Constitutional State of Minashiro','adopted':False},'flag_candidate':{'aspect_width_height':[3,2],'field':'#F6F4EC','lower_third_wave_band':'#176A75','three_small_lamps':'#DCA55A','symbolism':'history, regional cooperation and future; not island count or religion','artwork':None,'adopted':False},'language':{'id':'L08','family':'F07','contact_ids':['L06','L07'],'direction_candidate':'standard shared education, regional speech, independent writing system, borrowings; formal lexicon/grammar/speakers unknown'},'new_history_hypothesis':{'CV17-E1':'waterfront settlements and coastal exchange memory','CV17-E2':'local markets and co-management conventions','CV17-E3':'諸島盟約, provisional name for the origin of inter-island cooperation','CV17-E4':'workshop-to-modern manufacturing and transport; gradual constitutional and local autonomy evolution'},'institutions_names_candidate':['環議会','諸地域会議'],'institution_names_adopted':False,'cultural_event_candidate':{'name':'灯渡り祭','opt_in':True,'regional_variation':True,'religious_affiliation':None},'start_scenarios':[{'design_id':f'N08-START-D0{i}','context':ctx,'runtime_liv_id':None,'actual_household_id':None,'actual_asset_id':None} for i,ctx in enumerate(['birth_Chinagi','existing_early_career_Chinagi','existing_north_farm_workshop_interest','existing_relocation_to_southwest','existing_rural_autonomous_life'],1)],'actual_people':None,'actual_facilities':None,'actual_organizations':None,'actual_border':None,'actual_routes':None,'formal_nation_adoption':False}
out={'schema_version':'WORLD102-N08-R01','w101_baseline':baseline,'w101_sample_sha256':hashlib.sha256(w101.read_bytes()).hexdigest(),'source_catalog':sources,'source_hubs':hubs,'source_zones':zones,'source_brand_organizations':brands,'source_cv17_history_events':hist,'source_cv17_calendar_years':cal,'source_institution_codes':{k:only(k) for k in ['government','services','fiscal','justice','landrights','international']},'source_route_candidates':tr,'new_proposals':proposal,'geography_gate':'W71 candidate grid only; independent nature/area/route replay required; no hub-to-island binding or new geographic claims'}
checks={'same_country_id':out['w101_baseline']['country_id']=='N08','same_hub_ids':set(x['source']['hub_id'] for x in hubs)==set(baseline['people']['urban_hub_ids']),'same_zone_ids':set(z['zone_id'] for z in zones)==set(baseline['people']['zone_ids']),'population_conservation':sum(z['population'] for z in zones)==baseline['people']['population_candidate'],'urban_conservation':sum(int(x['source']['catchment_urban_total']) for x in hubs)==baseline['people']['urban_candidate'],'zone_population_hub_match':all(z['population']==int(next(h['source'] for h in hubs if h['source']['hub_id']==z['hub_id'])['catchment_urban_total']) for z in zones if z['kind']=='urban'),'brand_count':len(brands)==26,'same_brand_ids':set(x['brand_id'] for x in brands)==set(baseline['economy']['brand_ids']),'same_organization_ids':set(x['id'] for x in brands)==set(baseline['economy']['organization_ids']),'same_history_event_chain':[e['event_id'] for e in hist]==['CV17-E1','CV17-E2','CV17-E3','CV17-E4'] and all(e['parents']==([hist[i-1]['event_id']] if i else []) for i,e in enumerate(hist)),'same_calendar_event_keys':[e['event_id'] for e in hist]==[e['event_id'] for e in cal],'same_route_ids':all(set(x['id'] for x in tr[m])==set(baseline['transport']['modes'][m]['endpoint_refs']) for m in tr),'preserve_existing_brand_hub_bindings':all(x['city_id'] in baseline['people']['urban_hub_ids'] for x in brands),'preserve_government_codes':out['source_institution_codes']['government']['constitutional_form_id']==baseline['institutions']['constitutional_form_candidate'] and out['source_institution_codes']['government']['territorial_form_id']==baseline['institutions']['territorial_form_candidate'],'no_hub_island_claims':all(h['actual_island_id'] is None and h['admin_boundary_id'] is None for h in hubs),'no_runtime_entities':all(proposal[k] is None for k in ['actual_people','actual_facilities','actual_organizations','actual_border','actual_routes']),'no_adoption':not proposal['formal_nation_adoption'] and not proposal['flag_candidate']['adopted'] and not baseline['name']['formal_adoption'],'all_sources_match_blobs':all(hashlib.sha1(b'blob '+str(len((base/Path(v['path']).relative_to('docs/design')).read_bytes())).encode()+b'\0'+(base/Path(v['path']).relative_to('docs/design')).read_bytes()).hexdigest()==v['blob_sha'] for v in sources.values())}
out['validation']=checks
(target/'minashiro-detail.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
(target/'validation.json').write_text(json.dumps({'passed':sum(checks.values()),'failed':[k for k,v in checks.items() if not v],'checks':checks},indent=2)+'\n')
assert all(checks.values()), checks
