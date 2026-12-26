import json,gzip,pathlib,hashlib,sys
base=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else pathlib.Path('/tmp')
out=pathlib.Path(sys.argv[2]) if len(sys.argv)>2 else pathlib.Path('/tmp/livs-w102-root')
def p(group,f):
 q=base/group/f
 if q.exists():return q
 return base/('livs-w102-'+group)/f
def read(g,f):return json.load(open(p(g,f)))
lpath=pathlib.Path(sys.argv[3]) if len(sys.argv)>3 else pathlib.Path('/tmp/livs-w101-country/country-ledger.json.gz')
ledger={r['country_id']:r for r in json.load(gzip.open(lpath))['rows']}
east=read('east','country-profiles-east.json')['country_profiles']
west=read('west','profiles.json')['profiles']
mini=read('minashiro','minashiro-detail.json')
mref=read('minashiro','real-reference-proposals.json')
geo={r['id']:r for r in read('geography','geography.json')['countries']}
seed={r['country_id']:r for r in read('template','country-detail-seeds.json')}
checks=[]
def chk(x,b):checks.append({'name':x,'pass':bool(b)})
by={r['country_id']:('east',r) for r in east}|{r['country_id']:('west',r) for r in west}|{'N08':('minashiro',mini)}
total_hubs=set();total_brands=set();life=0;index=[]
for cid,(group,r) in by.items():
 L=ledger[cid]; P=L['people']; E=L['economy']; I=L['institutions']
 if group=='east':
  chk(cid+' people exact',r['settlements']['known']['people']==P)
  chk(cid+' economy exact',r['economy_brands']['known']['economy']==E)
  chk(cid+' no adoption/runtime',r['formal_adoption'] is False and r['runtime_ids'] is None)
  hubs=[x['raw_id'] for x in r['settlements']['proposal'] if '-U' in x['raw_id']]
  brands=[x['org_id'] for x in r['real_world_reference']['enterprise_references']]
  nlife=len(r['daily_life']['proposal'])
  doc='country-profiles-east.json'
 elif group=='west':
  chk(cid+' W101 exact',r['existing_W101_record']==L)
  chk(cid+' no adoption',r['identity']['adopted'] is False)
  hubs=[x['hub_id'] for x in r['settlements']['cities']]
  brands=[x['source_org_id'] for x in r['real_reference_coverage']['brands']]
  nlife=len(r['daily_life']['scenarios'])
  doc='profiles.json'
 else:
  chk(cid+' W101 exact',r['w101_baseline']==L)
  chk(cid+' no adoption/runtime',r['new_proposals']['formal_nation_adoption'] is False and r['new_proposals']['actual_people'] is None)
  hubs=[x['source']['hub_id'] for x in r['source_hubs']]
  brands=[x['id'] for x in mref['brand_reference']]
  nlife=len(r['new_proposals']['start_scenarios'])
  doc='minashiro-detail.json'
 chk(cid+' all fixed hubs',sorted(hubs)==sorted(P['urban_hub_ids']))
 chk(cid+' all existing orgs have individual reference',sorted(brands)==sorted(E['organization_ids']))
 chk(cid+' geography area (rounded)',round(geo[cid]['area_km2'],3)==L['geography']['land_km2'])
 chk(cid+' at least 2 life starts',nlife>=2)
 chk(cid+' common seed status not adopted',not seed[cid]['formal_adoption'])
 total_hubs.update(hubs);total_brands.update(brands);life+=nlife
 index.append({'country_id':cid,'profile':f'{group}/{doc}','section_anchor':cid,'template_seed':'template/country-detail-seeds.json','geographic_source':'geography/geography.json','existing_org_reference_count':len(brands),'hubs':hubs,'life_start_proposals':nlife,'formal_adoption':False,'runtime_generated':False})
chk('all eight and six continent coverage',set(by)==set(seed) and len(by)==8 and len({s['continent_id'] for s in seed.values()})==6)
chk('37 original hub candidates',len(total_hubs)==37)
chk('43 existing organization references',len(total_brands)==43)
out.mkdir(parents=True,exist_ok=True)
verification={'source_commit':'a66101ec4055a737f440addcd0ae17aaad8fd29a','scope':'candidate profile cross-file consistency only','checks':checks,'passed':sum(c['pass'] for c in checks),'total':len(checks),'all_profiles':len(index),'all_hubs':len(total_hubs),'existing_org_references':len(total_brands),'life_start_proposals':life,'actual_runtime':False}
(out/'integrated-country-index.json').write_text(json.dumps(index,ensure_ascii=False,indent=2)+'\n')
(out/'integration-validation.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2)+'\n')
print(verification['passed'],verification['total'],'countries',len(index),'hubs',len(total_hubs),'brands',len(total_brands),'life starts',life)
for c in checks:
 if not c['pass']:print('FAIL',c)
if not all(c['pass'] for c in checks):raise SystemExit(1)
