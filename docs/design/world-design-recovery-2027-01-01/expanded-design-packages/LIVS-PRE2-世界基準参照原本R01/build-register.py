from pathlib import Path
import csv,json,hashlib,collections
root=Path(__file__).parent
def read(name):return list(csv.DictReader((root/'source'/f'{name}.csv').open(encoding='utf-8-sig')))
def unique(rows,k):
 d={x[k]:x for x in rows};assert len(d)==len(rows);return d
def write(name,rows):
 with (root/name).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
c=unique(read('country'),'country_id');a=unique(read('content-country'),'country_id');s=unique(read('social'),'country_id');h=unique(read('hub'),'hub_id');b=unique(read('brands'),'canonical_brand_id');r=read('references')
assert len(c)==len(a)==len(s)==177 and c.keys()==a.keys()==s.keys()
assert len(h)==397 and len(b)==224 and len(r)==189
assert all(x['country_id'] in c for x in h.values()) and all(x['country_id'] in c for x in b.values())
assert all(c[k]['name_ja_candidate']==a[k]['LIVS_country']==s[k]['livs_name'] and c[k]['stable_grid_index']==s[k]['stable_grid_index'] for k in c)
assert {int(x['stable_grid_index']) for x in c.values()}==set(range(1,173))|set(range(175,180))
assert {k for k,x in c.items() if not x['reference_codes']}=={'P141','P142'}
new={k for k,x in c.items() if not x['W101_source_row']};assert new=={f'P{i}' for i in range(143,148)}
assert all(x['formal_border']=='False' and not x['actual_population'] and not x['actual_capacity'] for x in c.values())
assert all(x['formal_country_adopted']=='False' for x in a.values())
assert sum(int(x['legacy_grid_total']) for x in c.values())==500_000_000
assert sum(int(x['legacy_grid_urban']) for x in c.values())==350_000_000
assert sum(int(x['legacy_grid_rural']) for x in c.values())==150_000_000
assert sum(int(x['migration_candidate_total']) for x in c.values())==500_000_000
assert sum(int(c[k]['w108_land_cells_candidate']) for k in new)==4043
assert all(c[k]['legacy_grid_total']=='0' and not c[k]['new_natural_25pct_input'] for k in new)
assert all(x['approved']=='False' and x['game_pass']=='False' and not x['runtime_id'] for x in b.values())
assert all(x['adopted']=='False' for x in r)
assert all(x['actual_center_adopted']==x['actual_capacity_verified']==x['actual_travel_verified']=='False' for x in h.values())
assert all(x['actual_supply_verified']==x['actual_facilities_verified']=='False' for x in s.values())
bc=collections.Counter(x['country_id'] for x in b.values())
hc=collections.Counter(x['country_id'] for x in h.values())
rc=collections.Counter(x['country_id'] for x in r)
assert all(int(a[k]['W103_W104_brand_count'])==bc[k] for k in c)
assert all(int(s[k]['W105_hub_count'])==hc[k] for k in c if s[k]['W105_hub_count'])
rows=[]
for k,x in c.items():
 y=a[k];z=s[k]
 rows.append(dict(country_id=k,name_candidate=x['name_ja_candidate'],namespace=x['namespace'],index=x['stable_grid_index'],policy='177国固定開始基準・国別具体設定未採用',geography_reference=x['real_model_names_en'] or '未取得（国IDは存在）',candidate_cells=x['w108_land_cells_candidate'],candidate_km2=x['w108_area_km2_candidate'],W101_population=x['W101_people_candidate'],W105_grid_population=x['legacy_grid_total'],W107_reference_budget=x['W107_reference_budget_total'],W130_migration_comparison=x['migration_candidate_total'],actual_population='未確定',actual_capacity='未確定',city_candidate=y['major_city_candidate'],seat_candidate=y['government_seat_candidate'],new_capital_candidate=x['capital_candidate'],capital_ref=x['capital_reference'],W101_social='旧版あり・再計算' if k not in new else '未取得',hub_count=hc[k],brand_count=bc[k],reference_rows=rc[k],remaining='国境/首都位置/人口/供給/地域史/制度の正式採用未確認'+('；自然25%・社会原本欠落' if k in new else '')+('；地理参考空欄' if not x['reference_codes'] else '')))
for i in range(0,len(rows),60): write(f'country-register-{i//60+1:02}.tsv',rows[i:i+60])
# Stable field IDs, not new brand or actual asset IDs.
rows=[]
for k,x in b.items():
 rows.append(dict(brand_id=k,org_id=x['org_id'],country_id=x['country_id'],sector=x['sector'],candidate=x['LIVS_brand_candidate'],product=x['LIVS_product_seed'],source_scope=x['reference_scope'],source_id=x['source_id'],existing_ref=x['real_referent'],url=x['source_url'],visual=x['visual_state'],rights=x['rights_status'],needed=x['needed_fields'],blocker=x['blocker'],accepted='未採用・実物未確認'))
for i in range(0,len(rows),50):write(f'brand-register-{i//50+1:02}.tsv',rows[i:i+50])
rows=[]
for n,x in enumerate(r,1):
 rows.append(dict(row=f'W130-REF-ROW-{n:03}',country_id=x['country_id'],target_id=x['target_id'],model=x['model'],role=x['reference_role'],url=x['source_url'],source=x['source'],previous_evidence=x['evidence'],adaptation=x['livs_adaptation'],remaining=x['remaining'],state='索引候補・URL現況/利用権/寸法・原本採用未確認'))
for i in range(0,len(rows),45):write(f'reference-register-{i//45+1:02}.tsv',rows[i:i+45])
rows=[]
for k,x in h.items():
 rows.append(dict(hub_id=k,country_id=x['country_id'],old_zone=x['W101_zone_id'],source_kind=x['source_kind'],longitude=x['longitude'],latitude=x['latitude'],population_grid_candidate=x['W105_assigned_urban_candidate'],connection_candidate=x['W120_network_status'],service_candidate=x['W122_decision'],actual_status='位置/容量/運行未採用・未検証'))
for i in range(0,len(rows),100):write(f'hub-register-{i//100+1:02}.tsv',rows[i:i+100])
src=json.loads((root/'source-index.json').read_text())
for x in src:
 data=(root/x['file']).read_bytes();assert hashlib.sha256(data).hexdigest()==x['sha256']
stats=dict(country_rows=len(c),names_present=sum(bool(x['name_ja_candidate']) for x in c.values()),earth_refs_present=sum(bool(x['reference_codes']) for x in c.values()),formal_borders=0,actual_population=0,actual_capacity=0,old_social_rows=172,new_social_missing=5,legacy_grid_population=500_000_000,reference_country_candidates=175,brand_rows=len(b),brand_visual_candidates=sum(x['visual_state'].startswith('2D') for x in b.values()),brand_approved=0,reference_rows=len(r),reference_adopted=0,hub_rows=len(h),hub_network_status=dict(collections.Counter(x['W120_network_status'] for x in h.values())),hub_adopted=0,source_records=len(src),blob_exact=sum(x['check']=='blob_exact' for x in src),fixed_diff_text_only=sum(x['check']=='fixed_commit_patch_text_only' for x in src),product_tests=0)
with (root/'chapter-reference-routing.tsv').open() as f: routes=list(csv.DictReader(f,delimiter='\t'))
with (root/'production-reference-routing.tsv').open() as f: production=list(csv.DictReader(f,delimiter='\t'))
assert len(routes)==32 and len({x['経験章'] for x in routes})==32
assert sum(int(x['詳細度ブロック数']) for x in routes)==280 and sum(int(x['R03範囲行数']) for x in routes)==311
assert len(production)==15
assert all(set(x['参照パック'].split())<={f'R{i:02}' for i in range(1,15)} for x in routes)
stats.update(chapter_reference_routes=32,depth_blocks_routed=280,scope_rows_routed=311,production_inputs_routed=15,reference_pack_categories=14)
(root/'register-audit.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
print(stats)
