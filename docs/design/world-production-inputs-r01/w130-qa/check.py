import csv, json, hashlib, subprocess, collections
from pathlib import Path
p=Path(__file__).resolve().parent
root=p.parent
def read(f):
 return list(csv.DictReader((root/f).open(encoding='utf-8-sig')))
def maprows(f,key):
 rows=read(f); m={r[key]:r for r in rows}; assert len(m)==len(rows);return m
def j(f):return json.loads((root/f).read_text())
checks=[]
def check(name,expr): 
 assert expr,name
 checks.append(name)
fixed='e55d3f06fa900557832c38ad6b18a3dc0f57f37a'
refpath='docs/design/world-177-natural-review-r01/ledger/country-ledger-177.csv'
raw=subprocess.check_output(['git','-C',str(root/'livs-geo-cache'),'show',fixed+':'+refpath])
blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
check('fixed W108 blob',blob=='0e91a1fc14c141340d842ae72e5e0a3b9b1e7b1d')
ref={r['country_id']:r for r in csv.DictReader(raw.decode('utf-8-sig').splitlines())}
c=maprows('w130-country/country-177.csv','country_id')
u=maprows('w130-urban/country-urban-supply-crosswalk.csv','country_id')
a=maprows('w130-assets/country-content-177.csv','country_id')
check('exact W108 177 ID set four-way',len(ref)==177 and set(ref)==set(c)==set(u)==set(a))
new={'P143','P144','P145','P146','P147'}
for k,r in ref.items():
 check(k+' stable index/name/codes',r['stable_grid_index']==c[k]['stable_grid_index']==u[k]['stable_grid_index'] and r['name_ja']==c[k]['name_ja_candidate']==u[k]['livs_name']==a[k]['LIVS_country'] and r['reference_codes']==c[k]['reference_codes']==a[k]['real_codes_W108'])
 for b,cf,uf in [('population','legacy_grid_total','W105_population_legacy_grid'),('urban','legacy_grid_urban','W105_urban_grid'),('rural','legacy_grid_rural','W105_rural_grid')]:
  check(k+' '+b+' version',r['W105_grid_'+b+'_unchanged']==c[k][cf] and (u[k][uf]==c[k][cf] if k not in new else u[k][uf]=='' and c[k][cf]=='0'))
 check(k+' no actual population/capacity',c[k]['actual_population']==c[k]['actual_capacity']=='')
 check(k+' candidate mass balance',int(c[k]['migration_candidate_total'])==int(c[k]['migration_candidate_urban'])+int(c[k]['migration_candidate_rural']))
hubs=maprows('w130-urban/hub-crosswalk.csv','hub_id');zones=maprows('w130-urban/legacy-district-crosswalk.csv','zone_id')
check('all hub country IDs',len(hubs)==397 and all(r['country_id'] in ref and r['stable_grid_index']==ref[r['country_id']]['stable_grid_index'] for r in hubs.values()))
check('W101 528 district IDs and old 356 city',len(zones)==528 and sum(r['zone_class']=='urban' for r in zones.values())==356 and all(r['country_id'] in ref and (not r['hub_id'] or r['hub_id'] in hubs) for r in zones.values()))
brands=maprows('w130-assets/brand-ledger-224.csv','canonical_brand_id')
check('224 brand IDs and country joins',len(brands)==224 and all(r['country_id'] in ref for r in brands.values()))
check('no fabricated new country brand',not new.intersection(r['country_id'] for r in brands.values()))
scenarios=collections.defaultdict(list)
for r in read('w130-country/reserve-sensitivity.csv'):scenarios[r['reserve_pct_W107']].append(r)
for k,v in scenarios.items():
 check('scenario '+k+' exact 177, integer, global conservation',len(v)==177 and {r['country_id'] for r in v}==set(ref) and all(int(r['total_candidate'])==int(r['urban_candidate'])+int(r['rural_candidate']) and min(int(r['urban_candidate']),int(r['rural_candidate']))>=0 for r in v) and tuple(sum(int(r[f]) for r in v) for f in ('total_candidate','urban_candidate','rural_candidate'))==(500000000,350000000,150000000))
g=maprows('w130-chapters/chapter-acceptance.csv','gate_id')
check('202 design IDs no game pass',len(g)==202 and all(x['game_status']=='UNTESTED' for x in g.values()))
hg=maprows('w130-human/acceptance-r02.csv','game_test')
check('exact HL-G001..115 no live pass',set(hg)=={f'HL-G{i:03d}' for i in range(1,116)} and all(x['game_pass']=='False' for x in hg.values()))
sc=maprows('w130-root/scene-link.csv','scene_id')
check('all nine human scenes joined',set(sc)=={x['scene_id'] for x in hg.values()})
d=j('w130-root/district-fixture.json'); s=j('w130-chapters/street-fixtures.json')
check('EX01 source size cross-lane',(d['EX01_room_bound_height_m'][2]-d['EX01_room_bound_height_m'][0],d['EX01_room_bound_height_m'][4],d['EX01_room_bound_height_m'][3]-d['EX01_room_bound_height_m'][1])==tuple(s['room']['size_m']))
# STxx scenario references must exist as real design IDs (not independent tests).
for a1 in s['scenario']:
 check(a1['id']+' gate refs',set(a1['gates'].split())<=set(g))
gaps=maprows('w130-root/gap-routing.csv','gap_id')
check('99 exact source gaps kept, no closed flag',len(gaps)==99 and all(x['status']=='open_or_partial' for x in gaps.values()))
report={'snapshot':fixed,'passed':len(checks),'checks':checks,'scenario_sums':{k:[sum(int(r[f]) for r in v) for f in ('total_candidate','urban_candidate','rural_candidate')] for k,v in scenarios.items()},'scope':'cross-lane static and fixed-source checks only','limits':['Both layouts remain candidates. Root 200x160m with D-IDs and chapter 120x100m are alternate layouts, not one spatial world. ST01..12 usable as scenario catalog after remapping.','Zero old population in W108 for new 5 means unchanged legacy grid; null in urban ledger means unavailable new estimate. Neither is actual population.','Contract synthetic P01/P02 do not claim a real ledger. Separate catalog adapter now binds W108 exact IDs/version; this independent QA checks static inputs only.','Country reserve sensitivity does not update districts, facility/sector demand, actual live population, nor 25% natural allocation.','Chapter, human and synthetic fixture checks do not evidence clinical/behavior/visual/real-world or game acceptance.']}
(p/'crosscheck.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(len(checks), 'pass')
