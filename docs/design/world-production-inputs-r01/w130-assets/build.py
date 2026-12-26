import csv, json, hashlib, subprocess, sys
from pathlib import Path
from collections import Counter
BASE='e55d3f06fa900557832c38ad6b18a3dc0f57f37a'
OUT=Path(__file__).resolve().parent
REPO=Path(sys.argv[1]) if len(sys.argv)>1 else OUT.parent/'livs-geo-cache'
CACHE=Path(sys.argv[2]) if len(sys.argv)>2 else None
P={}
def load(p,alias=None,kind='json'):
    path='docs/design/'+p
    sha=subprocess.check_output(['git','-C',str(REPO),'rev-parse',BASE+':'+path],text=True).strip()
    local=CACHE/(alias or Path(p).name) if CACHE else None
    b=local.read_bytes() if local and local.exists() else subprocess.check_output(['git','-C',str(REPO),'show',BASE+':'+path])
    if hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=sha:
        b=subprocess.check_output(['git','-C',str(REPO),'show',BASE+':'+path])
    assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==sha, path
    P[path]={'git_blob':sha,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
    if kind=='text': return b.decode('utf-8-sig')
    if kind=='csv':return list(csv.DictReader(b.decode('utf-8-sig').splitlines()))
    return json.loads(b)
def save(n,rows):
    with (OUT/n).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def js(n,v): (OUT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def joined(x):return ' ; '.join(map(str,x))
M='world-model-reference-r01/'
B='world-population-urban-visual-r01/brand/'
S='livs-skill-architecture-r01/'
a=load(M+'index/country-model-index.json')['rows']
b=load('world-177-natural-review-r01/ledger/country-ledger-177.csv',kind='csv')
q=load(B+'brand-visual-queue-224.json')
v=load(B+'brand-visual-candidates.json')
l=load(M+'brand-refs/brand-reference-links.json')
s=load(M+'brand-refs/source-register.json')
t=load(B+'domestic-sector-visual-template.json')
skills=load(S+'skill-map.csv',kind='csv')
evals=load(S+'skill-eval-cases.csv',kind='csv')
oss=load('livs-deformable-physics-skills-r01/oss-candidates.csv',kind='csv')
manifest=load(S+'vendor/blender-skills-1.3.0/manifest.json')
nano=load(S+'nano-code2video-r01/fixture/result.json')
style=load('01-human-liv-style-guide.md',kind='text')
common_style=load('livs-style-guide.md',kind='text')
east=load(M+'east-refs/references.json','references.json')
mina=load('world-representative-countries-r01/minashiro/real-reference-proposals.json')
europe=load(M+'Europe/country-profiles-Europe.json')['country_profiles']
second=load(M+'index/C2-second-wave-profiles.json')
world=load(M+'world-refs/references.json','world-refs-references.json')['records']
# W103 source ID versus W104 org-ID alias. Preserve both (not runtime IDs).
idx={x['country_id']:x for x in a}; countries={x['country_id']:x for x in b}
links={x['org_id']:x for x in l}; visual={x['brand_id']:x for x in v}; source={x['source_id']:x for x in s}
assert len(idx)==172 and len(countries)==177 and set(idx)<=set(countries)
assert len(links)==len(q)==224 and set(links)=={x['brand_id'] for x in q}
assert len(visual)==9 and set(visual)<set(links)
extra={'OMN':'オマーン','ARE':'アラブ首長国連邦','KWT':'クウェート','QAT':'カタール','PSX':'パレスチナ地域'}
brands=[]
for x in q:
 k=x['brand_id']; y=links[k]; z=visual.get(k,{})
 refs=[source[r] for r in y['source_ids']]
 assert x['country_id']==y['country_id'] and y['country_id'] in countries
 assert x['source_ref_ids']==y['source_ids']
 assert not any(r['rights']['allow_asset_reuse'] for r in refs)
 assert x['design_candidate_id']==z.get('design_id')
 brands.append(dict(org_id=k,canonical_brand_id=y['brand_id'],country_id=x['country_id'],country_name=countries[x['country_id']]['name_ja'],sector=x['sector'],LIVS_product_seed=x['product_seed'],LIVS_brand_candidate=z.get('brand_ja',''),reference_scope=x['reference_scope'],real_referent=joined(r['referent_name'] for r in refs),source_id=joined(y['source_ids']),source_url=joined(r['source_url'] for r in refs),prior_reference_status=y['official_source_status'],needed_fields=y['design_fields'],blocker=y['remaining_gap'],concept_id=x['design_candidate_id'],visual_state=x['visual_state'],rights_status='reference only; media/mark/shape NOT reusable; clearance pending',runtime_id='',approved=False,game_pass=False))
save('brand-ledger-224.csv',brands)
counts=Counter(x['country_id'] for x in brands); model=[]
for k,x in countries.items():
 old=idx.get(k); isnew=(old is None)
 model.append(dict(country_id=k,LIVS_country=x['name_ja'],real_geography_model=old['model_display_ja'] if old else extra[x['reference_codes']],real_codes_W103=joined(i['code'] for i in old['W70_atlas_footprints']) if old else '',real_codes_W108=x['reference_codes'],major_city_candidate=old['primary_city_candidate'] if old else '',government_seat_candidate=old['government_seat_candidate'] if old else x['capital_candidate'],name_version='W103 index+W108 geometry' if old else 'W108 new candidate',W103_W104_brand_count=counts[k],country_brand_status='new country, no seed; independent domestic/sector research required' if isnew else 'existing seed candidates only',formal_country_adopted=False,real_model_type='geography only; culture/city function references separate'))
save('country-content-177.csv',model)
city=[]
for x in world:
 city.append(dict(country_id=x['country_id'],target_id=x['target_key'],model=x['reference_name'],reference_role=x['category'],source_url=x['official_source_url'],livs_adaptation=x['livs_original_adaptation'],evidence=x['source_status'],remaining=x['physical_validation_needed'],source=M+'world-refs/references.json',adopted=False))
for p in europe:
 for i,x in enumerate(p['real_world_reference']['geography_and_city']):
  city.append(dict(country_id=p['country_id'],target_id=p['country_id']+'-EU-'+str(i+1),model=x['place'],reference_role=x['reference_characteristics'],source_url=x['source_url'],livs_adaptation=x['LIVS_use_proposal'],evidence='W103 proposal',remaining='local dimensions/transport/access/function unverified',source=M+'Europe/country-profiles-Europe.json',adopted=False))
for p in second:
 x=p['real_reference'];city.append(dict(country_id=p['id'],target_id=p['id']+'-EU2',model=x['city'],reference_role='city_function_reference',source_url=x['official_url'],livs_adaptation=x['reference_only'],evidence='W103 proposal',remaining='actual independent street design unverified',source=M+'index/C2-second-wave-profiles.json',adopted=False))
for x in east['places']+east['brands']:
 city.append(dict(country_id=x['country_id'],target_id=x['id'],model=x['reference'],reference_role=x['compare'],source_url=x['url'],livs_adaptation=x['design'],evidence=x['status'],remaining='dimensions, materials, service capacity, location and real engine usage unverified',source=M+'east-refs/references.json',adopted=False))
for i,x in enumerate(mina['country_city_society']):
 city.append(dict(country_id='N08',target_id='N08-MINA-'+str(i+1),model=x['reference'],reference_role=x['target'],source_url=x['source'] or '',livs_adaptation=x['changed'],evidence=x['status'],remaining='prior proposal, details and rights unverified',source='world-representative-countries-r01/minashiro/real-reference-proposals.json',adopted=False))
assert all(x['country_id'] in countries for x in city)
assert len({(x['source'],x['target_id']) for x in city})==len(city)
assert len(source)==52 and len(t)==15 and len(skills)==22
assert sum(x['D_candidate_count'] for x in t)==172
assert all(not x['approved'] and not x['game_pass'] and not x['runtime_id'] for x in brands)
save('reference-examples.csv',city)
save('skill-ledger.csv',[dict(**x,release_status='not installed/qualified by this audit',production_entry='matched A/B, negative cases, editable original, native integration, independent visual/game gates',source=S+'skill-map.csv') for x in skills])
save('oss-candidates.csv',oss)
save('skill-eval-cases.csv',evals)
save('sector-template-15.csv',[dict(**{k:v for k,v in x.items() if not isinstance(v,list)},source_ids=joined(x['source_ids']),domain_fields=joined(x['domain_fields']),future_country_specific_required=True) for x in t])
js('validation.json',{'scope':'source data joins, not gameplay or new output adoption','source_commit':BASE,'country_rows':len(model),'new_no_brand_rows':len([x for x in model if x['country_id'] not in idx and x['W103_W104_brand_count']==0]),'brand_rows':len(brands),'individual':sum(x['reference_scope']=='individual_candidate' for x in brands),'domestic':len(brands)-sum(x['reference_scope']=='individual_candidate' for x in brands),'concepts':len(visual),'unproduced':len(brands)-len(visual),'game_pass':0,'source_records':len(source),'sector_templates':len(t),'city_and_service_reference_examples':len(city),'skill_rows':len(skills),'oss_rows':len(oss),'eval_rows':len(evals),'archive':{k:manifest[k] for k in ('upstream','commit','version','disposition','skills','references')},'nano_abstract_fixture':nano,'all_joins_verified':True,'unverified':['actual 3D model, material, use/operation, rights and trademark clearance','country-specific new five brands','world content completeness','all tools installation/performance','Windows/runtime']})
js('source-manifest.json',P)
