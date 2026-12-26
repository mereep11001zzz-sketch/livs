"""W130 reproducible candidate bridge. All sources content-addressed; never change source data."""
import csv,json,gzip,hashlib,subprocess,sys,io,pathlib,collections,math
from fractions import Fraction
from decimal import Decimal
from copy import deepcopy
R=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '../livs-geo-cache')
O=pathlib.Path(sys.argv[2] if len(sys.argv)>2 else '.')
S='e55d3f06fa900557832c38ad6b18a3dc0f57f37a'
srcs={
 'w101':('world-country-ledger-r01/country-ledger.json.gz','16460b750709e3ff9d8f12e8819c4d607f425fcb'),
 'w104':('world-population-urban-visual-r01/population/country-comparison.csv','d77191908aa3c6b4530800716c13299142e5cec2'),
 'w105':('world-urban-supply-review-r01/population/country-grid-summary.csv','218087da028ec607f85b19d71288b086dcbd616a'),
 'w108':('world-177-natural-review-r01/ledger/country-ledger-177.csv','0e91a1fc14c141340d842ae72e5e0a3b9b1e7b1d'),
 'mapping':('world-177-natural-review-r01/ledger/new-country-stable-mapping.csv','3c540223a02902df13a5a666b34a98792a0a0086'),
 'namespace':('world-177-natural-review-r01/ledger/numeric-namespace-contract.json','6587d21bda3153c55e9de9a631e90ffbffe6c78e'),
 'w107':('world-177-natural-review-r01/supply/W107-country-candidates.json','1add5a7919710add02cfa2e69eb26ac14754d7b0'),
 'ref':('world-population-urban-visual-r01/population/reference-population-input.json','3db65a622ad8815b8c9e0e581ed03ed2629607ab'),
}
def source(k):
 p,h=srcs[k]
 b=subprocess.check_output(['git','-C',str(R),'show',f'{S}:docs/design/{p}'])
 assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==h,k
 return b
def rows(k): return list(csv.DictReader(io.StringIO(source(k).decode('utf-8-sig'))))
def key(items,k): return {r[k]:r for r in items}
w101=key(json.loads(gzip.decompress(source('w101')))['rows'],'country_id')
w104=key(rows('w104'),'raw_id'); w105=key(rows('w105'),'raw_id'); w108=key(rows('w108'),'country_id'); mapping=key(rows('mapping'),'country_id')
w107=key(json.loads(source('w107')),'reference')
ref=json.loads(source('ref')); ns=json.loads(source('namespace'))
ids=list(w108); old=list(w101); new=list(mapping)
checks=[]
def ck(name,cond):
 if not cond: raise AssertionError(name)
 checks.append(name)
ck('177 stable rows',len(ids)==177 and len(w108)==177)
ck('172 old keys exact',set(old)==set(w104)==set(w105)==set(ids)-set(new))
ck('new keys',new==['P143','P144','P145','P146','P147'])
ck('numeric namespace',sorted(int(r['stable_grid_index']) for r in w108.values())==list(range(1,173))+list(range(175,180)))
ck('4043 new land cells',sum(int(w108[k]['W108_land_cells_candidate']) for k in new)==4043)
ck('697 detached retained',sum(r['cells'] for r in ns['W108_active_detached_preserved'])==697)
iso_path=pathlib.Path('/usr/share/iso-codes/json/iso_3166-1.json')
models={x['alpha_3']:x.get('common_name',x['name']) for x in json.loads(iso_path.read_text())['3166-1']}
models.update(CYN='Northern Cyprus (Natural Earth reference)',KOS='Kosovo (Natural Earth reference)',SDS='South Sudan',SOL='Somaliland (Natural Earth reference)',SAH='Western Sahara',PSX='Palestinian territories',ATF='French Southern Territories',KOR='South Korea',PRK='North Korea',COD='Democratic Republic of the Congo',COG='Republic of the Congo',USA='United States',GBR='United Kingdom',ARE='United Arab Emirates',RUS='Russia',IRN='Iran',TWN='Taiwan')
def counts(k):
 r=w108[k]; return tuple(int(r['W105_grid_'+n+'_unchanged']) for n in ['population','urban','rural'])
def reserve(k):
 r=w108[k]; return tuple(int(r['W107_reference_budget_'+n+'_comparison']) for n in ['population','urban','rural'])
def apportion(total,weights):
 denominator=sum(weights.values())
 assert 0<=total<=denominator and denominator>0
 quota={k:Fraction(total*v,denominator) for k,v in weights.items()}
 whole={k:int(v) for k,v in quota.items()}
 for k in sorted(quota,key=lambda k:(-(quota[k]-whole[k]),k))[:total-sum(whole.values())]: whole[k]+=1
 assert sum(whole.values())==total
 return whole
w101tot=[0]*3
for k in old:
 a,b,c,d=w101[k],w104[k],w105[k],w108[k]
 w1=tuple(a['people'][i+'_candidate'] for i in ['population','urban','rural'])
 w1b=tuple(int(b['baseline_'+i]) for i in ['population','urban','rural'])
 w4=tuple(int(b['candidate_'+i]) for i in ['population','urban','rural'])
 w5=tuple(int(c[i]) for i in ['population','urban','rural'])
 ck(k+' W101/W104 old match',w1==w1b)
 ck(k+' W104/W105/W108 candidate match',w4==w5==counts(k))
 ck(k+' grid index',int(c['country_grid_index'])==int(d['stable_grid_index']))
 w101tot=[i+j for i,j in zip(w101tot,w1)]
ck('W101 totals',w101tot==[500000000,350000000,150000000])
ck('W105 totals',[sum(counts(k)[i] for k in ids) for i in range(3)]==[500000000,350000000,150000000])
for k in new:
 a,b,c=w108[k],mapping[k],w107[mapping[k]['reference_code']]
 ck(k+' migration crosswalk',counts(k)==(0,0,0) and int(a['stable_grid_index'])==int(b['stable_grid_index']) and a['reference_codes']==b['reference_code'] and a['name_ja']==b['new_name_ja'] and a['old_W107_alias']==b['W107_candidate_alias']==c['provisional_independent_id'] and int(a['W108_land_cells_candidate'])==int(b['land_cells'])==c['land_cells'])
 ck(k+' reference budget',reserve(k)==(c['conditional_reference_budget_population'],c['conditional_urban_70pct_comparison'],c['conditional_rural_30pct_comparison']) and reserve(k)[0]==sum(reserve(k)[1:]))
 ck(k+' unknown preserved',not a['live_population'] and not a['new_natural_25pct_input'] and not a['actual_capacity'] and c['natural_25pct_input'] is None and c['live_population'] is None)
 # source W107 is a WB 2024 75% reference-budget component, not a final allocation
 if c['world_bank_statistical_code'] in ref['values']:
  ck(k+' WDI source concurrence',ref['values'][c['world_bank_statistical_code']]['value']==c['world_bank_2024_population'])
scenarios={}
for pct in [0,75,100,125]:
 # Scale each W107 reference urban/rural independently, rounded half-up.
 allocation={k:tuple((v*pct+50)//100 for v in reserve(k)[1:]) for k in new}
 budget=[sum(v[i] for v in allocation.values()) for i in (0,1)]
 debits=[apportion(budget[i],{k:counts(k)[i+1] for k in old}) for i in (0,1)]
 case={k:(counts(k)[1]-debits[0][k],counts(k)[2]-debits[1][k]) for k in old}|allocation
 ck(f'scenario {pct} exact world categories',[sum(v[i] for v in case.values()) for i in (0,1)]==[350000000,150000000])
 ck(f'scenario {pct} nonnegative',all(min(v)>=0 for v in case.values()))
 scenarios[str(pct)]=case
ledger=[]
for k in ids:
 a=w108[k]; cs=[x for x in a['reference_codes'].split(';') if x]
 r={'country_id':k,'stable_grid_index':int(a['stable_grid_index']),'namespace':'W108','reference_codes':a['reference_codes'],'real_model_names_en':'; '.join(models.get(x,x+' (unmapped code)') for x in cs) if cs else None,'name_ja_candidate':a['name_ja'],'w108_land_cells_candidate':int(a['W108_land_cells_candidate']),'w108_area_km2_candidate':float(a['W108_area_km2_candidate']),'border_status':a['border_status'],'formal_border':False,'W101_source_row':k if k in old else None,'W101_people_candidate':w101[k]['people']['population_candidate'] if k in old else None,'W101_urban_candidate':w101[k]['people']['urban_candidate'] if k in old else None,'W101_rural_candidate':w101[k]['people']['rural_candidate'] if k in old else None,'legacy_grid_total':counts(k)[0],'legacy_grid_urban':counts(k)[1],'legacy_grid_rural':counts(k)[2],'legacy_hubs':int(a['W105_hubs_unchanged']),'W107_reference_budget_total':reserve(k)[0] if k in new else None,'W107_reference_budget_urban':reserve(k)[1] if k in new else None,'W107_reference_budget_rural':reserve(k)[2] if k in new else None,'actual_population':None,'actual_capacity':None,'new_natural_25pct_input':None,'migration_candidate_total':sum(scenarios['100'][k]),'migration_candidate_urban':scenarios['100'][k][0],'migration_candidate_rural':scenarios['100'][k][1],'population_status':'comparison_not_runtime' if k in old else 'blocked_unknown','social_status':'W101_old_candidate_recompute_required' if k in old else 'missing_W101_social_row','capital_candidate':a['capital_candidate'] or None,'capital_reference':mapping[k]['capital_reference'] if k in new else None,'W107_old_alias':a['old_W107_alias'] or None}
 ledger.append(r)
ck('legacy 397 centers',sum(r['legacy_hubs'] for r in ledger)==397)
ck('all live population null',all(r['actual_population'] is None and r['actual_capacity'] is None for r in ledger))
ck('all candidate totals',sum(r['migration_candidate_total'] for r in ledger)==500000000)
ck('new reference unique aliases',len({r['W107_old_alias'] for r in ledger if r['W107_old_alias']})==5)
# Negative tests: duplicate ID, special grid code, naive addition, nonnegative reserve.
def valid(rows):
 return len(rows)==177 and len({r['country_id'] for r in rows})==177 and sorted(r['stable_grid_index'] for r in rows)==list(range(1,173))+list(range(175,180)) and all(r['actual_population'] is None and r['migration_candidate_total']==r['migration_candidate_urban']+r['migration_candidate_rural'] and min(r['migration_candidate_urban'],r['migration_candidate_rural'])>=0 for r in rows) and sum(r['migration_candidate_urban'] for r in rows)==350000000 and sum(r['migration_candidate_rural'] for r in rows)==150000000
ck('validator accepted candidate',valid(ledger))
for name,mut in [('duplicate id',lambda x:x[1].update(country_id=x[0]['country_id'])),('special grid code',lambda x:x[0].update(stable_grid_index=173)),('runtime inflation',lambda x:x[-1].update(actual_population=x[-1]['migration_candidate_total'])),('negative urban',lambda x:x[0].update(migration_candidate_urban=-1)),('naive additional headcount',lambda x:x[0].update(migration_candidate_total=x[0]['migration_candidate_total']+1362179))]:
 z=deepcopy(ledger);mut(z); ck('reject '+name,not valid(z))
def csvout(name,data):
 with (O/name).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
def jsonout(name,data): (O/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
csvout('country-177.csv',ledger)
jsonout('country-177.json',{'schema_version':'WORLD130-C-country-bridge-v1','source_commit':S,'rows':ledger})
csvout('reserve-sensitivity.csv',[{'reserve_pct_W107':p,'country_id':k,'urban_candidate':v[0],'rural_candidate':v[1],'total_candidate':sum(v),'delta_total_from_W105':sum(v)-counts(k)[0],'status':'budget_sensitivity_not_actual'} for p,c in scenarios.items() for k,v in c.items()])
# Preserve exact W101 references rather than promote same-vintage old socioeconomic fields.
jsonout('social-source-bridge.json',{'schema_version':'WORLD130-C','rows':[{'country_id':k,'W101_source_revision':w101[k]['revision'] if k in old else None,'W101_zone_ids':w101[k]['people']['zone_ids'] if k in old else None,'W101_source_refs':w101[k]['refs'] if k in old else None,'future_social_row':None,'status':'old_source_pointer_recompute_population_dependent_fields' if k in old else 'new_country_social_design_missing'} for k in ids]})
social=O/'social-source-bridge.json'
social_raw=social.read_bytes()
(O/'social-source-bridge.json.gz').write_bytes(gzip.compress(social_raw,mtime=0))
social.unlink()
def demand(u,r): return (14*(120*u+80*r),14*(3500*u+2000*r),42*(u+r),10*u+3*r,120*u+250*r+1000*(u+r))
supply=[]
for p,c in scenarios.items():
 for k,(u,r) in c.items():
  water,power,meals,rides,area=demand(u,r)
  supply.append({'reserve_pct_W107':p,'country_id':k,'water_L_14d':water,'electricity_Wh_14d':power,'meals_14d':meals,'rides_14d':rides,'exclusive_land_pressure_m2':area,'exclusive_land_pressure_pct':round(area/1e6/float(w108[k]['W108_area_km2_candidate'])*100,3) if float(w108[k]['W108_area_km2_candidate'])>0 else None,'supply_capacity':None,'status':'W108 comparison coefficients only, not capacity'})
 ck('demand conservation '+p, [sum(x[i] for x in [demand(*v) for v in c.values()]) for i in range(4)]==[756000000000,21350000000000,21000000000,3950000000])
csvout('supply-sensitivity.csv',supply)
jsonout('source-manifest.json',{'commit':S,'sources':{k:{'path':'docs/design/'+v[0],'git_blob_sha':v[1]} for k,v in srcs.items()},'social_source_bridge_decompressed_sha256':hashlib.sha256(social_raw).hexdigest(),'model_label_catalog':{'path':'iso-codes/iso_3166-1.json','sha256':hashlib.sha256(iso_path.read_bytes()).hexdigest(),'non_iso_override':models.get('PSX')}})
jsonout('validation.json',{'pass':len(checks),'fail':0,'checks':checks,'old_rows':len(old),'new_rows':len(new),'world_totals_each_scenario':[500000000,350000000,150000000],'new_reserve_totals':{p:[sum(sum(c[k]) for k in new),sum(c[k][0] for k in new),sum(c[k][1] for k in new)] for p,c in scenarios.items()},'runtime_ready':False})
print('PASS',len(checks),'world total and candidate debts',[(p,sum(sum(c[k]) for k in new)) for p,c in scenarios.items()])
