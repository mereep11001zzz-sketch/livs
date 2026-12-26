from pathlib import Path
import csv,json,hashlib
P=Path(__file__).resolve().parent; B=P.parent
def csvrows(d,n):
 return list(csv.DictReader((B/d/n).open(encoding='utf-8-sig')))
def keyed(rows,k):
 d={r[k]:r for r in rows};assert len(d)==len(rows)
 return d
country=keyed(csvrows('w130-country','country-177.csv'),'country_id')
urban=keyed(csvrows('w130-urban','country-urban-supply-crosswalk.csv'),'country_id')
asset=keyed(csvrows('w130-assets','country-content-177.csv'),'country_id')
assert set(country)==set(urban)==set(asset) and len(country)==177
new={f'P{i}' for i in range(143,148)}
assert set(country)-new==set(country)-{k for k,r in country.items() if not r['W101_source_row']}
for k,r in country.items():
 assert r['stable_grid_index']==urban[k]['stable_grid_index']
 assert r['name_ja_candidate']==urban[k]['livs_name']==asset[k]['LIVS_country']
 assert not r['actual_population'] and not r['actual_capacity']
 if k in new:
  # Historical grid cell population is zero, but no demographic allocation exists.
  assert not urban[k]['W105_population_legacy_grid'] and int(r['legacy_grid_total'])==0
  assert asset[k]['W103_W104_brand_count']=='0'
 else:
  assert int(r['legacy_grid_total'])==int(urban[k]['W105_population_legacy_grid'])
  assert int(r['W101_people_candidate'])==int(urban[k]['W101_population_candidate'])
assert sum(int(r['migration_candidate_total']) for r in country.values())==500_000_000
assert sum(int(r['migration_candidate_urban']) for r in country.values())==350_000_000
assert sum(int(r['migration_candidate_rural']) for r in country.values())==150_000_000
assert len(csvrows('w130-urban','hub-crosswalk.csv'))==397
assert len(csvrows('w130-urban','legacy-district-crosswalk.csv'))==528
h=csvrows('w130-human','acceptance-r02.csv')
c=csvrows('w130-chapters','chapter-acceptance.csv')
assert len(h)==115 and len({r['game_test'] for r in h})==115
assert all(r['game_pass'].lower()=='false' for r in h)
assert len(c)==202 and len({r['gate_id'] for r in c})==202 and all(r['game_status']=='UNTESTED' for r in c)
g=csvrows('w130-root','gap-routing.csv')
assert len(g)==99 and len({r['gap_id'] for r in g})==99
sc=csvrows('w130-human','scene-catalog.csv');sl=csvrows('w130-root','scene-link.csv')
assert {r['scene_id'] for r in sc}=={r['scene_id'] for r in sl}
# verify all dependencies and that no production node is permitted without AUTH
nodes=json.loads((P/'production-dag.json').read_text())['nodes'];n={x['id']:x for x in nodes};assert len(n)==len(nodes)
def ancestors(i,stack=()):
 assert i in n and i not in stack
 return {p for k in n[i]['depends'] for p in [k,*ancestors(k,stack+(i,))]}
for i,x in n.items():
 a=ancestors(i)
 if x['scope'] in ['production','release_gate','wide_world_expansion']:assert 'AUTH' in a
assert 'G2a-P0' in ancestors('G5')
result={'country_ids_exact_match':177,'old_population_match':172,'new_legacy_zero_vs_null_explicit':5,'global_migration_candidate':[500000000,350000000,150000000],'districts':528,'hubs':397,'human_gate_rows':115,'chapter_and_intro_direction_rows':202,'human_game_pass':0,'chapter_game_pass':0,'gap_rows_routed':99,'human_scene_links':9,'acyclic_dependency_nodes':len(n),'production_authorization':False,'scope':'design file cross-lane validation; no runtime/adoption/actual population verification'}
(P/'integration-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(result)
