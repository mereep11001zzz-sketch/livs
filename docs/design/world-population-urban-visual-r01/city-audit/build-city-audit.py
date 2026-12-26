import csv,json,math,pathlib,hashlib,sys
from collections import Counter
p=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/livs-w104-population/country-comparison.csv')
m=pathlib.Path(sys.argv[2] if len(sys.argv)>2 else '/tmp/livs-w103-index/country-model-index.json')
out=pathlib.Path(sys.argv[3] if len(sys.argv)>3 else '/tmp/livs-w104-city-audit');out.mkdir(parents=True,exist_ok=True)
S=list(csv.DictReader(open(p,encoding='utf-8-sig')));M={r['country_id']:r for r in json.load(open(m))['rows']}
assert len(S)==len({r['raw_id'] for r in S})==172 and set(r['raw_id'] for r in S)==set(M)
assert sum(int(r['candidate_population']) for r in S)==500_000_000
assert sum(int(r['candidate_urban']) for r in S)==350_000_000
rows=[]
for s in S:
 id=s['raw_id'];u=int(s['candidate_urban']);ou=int(s['baseline_urban']);hub=int(s['baseline_hub_count'])
 area=float(s['W88_urban_footprint_km2_candidate_not_actual']);old_density=ou/area if area else None;new_density=u/area if area else None
 flags=json.loads(s['flags'])
 # No "maximum city population"; hypothetical average catchment planning tests, including satellites and neighborhood services.
 cases={f'avg_{n}_people':{'comparison_count_to_review':max(hub, math.ceil(u/n)), 'extra_over_existing':max(0,math.ceil(u/n)-hub)} for n in [250000,500000,1000000]}
 rows.append({'country_id':id,'real_model':M[id]['model_display_ja'],'LIVS_name':M[id]['livs_ja'],'regional_forum':M[id]['regional_forum'],'source_continent':','.join(sorted({f['source_continent'] or 'unknown' for f in M[id]['W70_atlas_footprints']})),'baseline_population':int(s['baseline_population']),'candidate_population':int(s['candidate_population']),'baseline_urban':ou,'candidate_urban':u,'old_hub_count':hub,'old_hub_ids':json.loads(s['baseline_hub_ids']),'urban_ratio':u/ou if ou else None,'old_urban_footprint_km2':area,'baseline_urban_density_diagnostic':old_density,'candidate_density_if_old_footprint_unchanged':new_density,'overall_land_density_candidate':float(s['candidate_density_per_km2']),'catchment_sensitivity':cases,'flags':flags,'actual_city_or_hub_created':False})
assert sum(r['old_hub_count'] for r in rows)==356
summary={'source_population_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'countries':172,'fixed_old_hubs':356,'urban_pressure_double_or_more':sum(r['urban_ratio']>=2 for r in rows),'urban_half_or_less':sum(r['urban_ratio']<=.5 for r in rows),'land_density_ge_500':sum(r['overall_land_density_candidate']>=500 for r in rows),'source_geo_flag_counts':dict(Counter(x for r in rows for x in r['flags'])),'catchment_comparison_totals':{k:{'comparison_count':sum(r['catchment_sensitivity'][k]['comparison_count_to_review'] for r in rows),'additional_review_count':sum(r['catchment_sensitivity'][k]['extra_over_existing'] for r in rows)} for k in rows[0]['catchment_sensitivity']},'actual_hubs_generated':0,'formal_adoption':False}
eu=[r for r in rows if r['regional_forum']=='RF02' and r['source_continent']=='Europe'];summary['C2_Europe_footprint']={'countries':len(eu),'old_population':sum(x['baseline_population'] for x in eu),'candidate_population':sum(x['candidate_population'] for x in eu),'old_hubs':sum(x['old_hub_count'] for x in eu)}
summary['highest_increase_flags']=sorted(rows,key=lambda r:r['urban_ratio'],reverse=True)[:8]
(out/'city-catchment-audit.json').write_text(json.dumps({'summary':summary,'rows':rows},ensure_ascii=False,indent=2)+'\n')
with open(out/'city-catchment-audit.csv','w',encoding='utf-8-sig',newline='') as f:
 cols=['country_id','real_model','LIVS_name','baseline_population','candidate_population','baseline_urban','candidate_urban','old_hub_count','urban_ratio','old_urban_footprint_km2','candidate_density_if_old_footprint_unchanged','overall_land_density_candidate','250k_compare_count','500k_compare_count','1000k_compare_count','flags']
 w=csv.DictWriter(f,cols);w.writeheader()
 for r in rows:
  x={k:r[k] for k in cols if k in r};x['flags']=';'.join(r['flags'])
  for j,k in [('250k','avg_250000_people'),('500k','avg_500000_people'),('1000k','avg_1000000_people')]:x[j+'_compare_count']=r['catchment_sensitivity'][k]['comparison_count_to_review']
  w.writerow(x)
s='# WORLD104｜都市受け皿と人口の感度比較（全172国）\n\n人口班のscreened比較候補を入力。現行356都市拠点のIDを保持したまま、国別都市人口・旧W88都市面積候補・既存拠点数を照合した。人口需要の比較は実在施設・住宅面積・収容能力・独立市街地の実数ではない。\n\n'
s+=f"欧州地理モデル38国域の人口候補は {summary['C2_Europe_footprint']['old_population']:,} → {summary['C2_Europe_footprint']['candidate_population']:,}。全体の都市人口は3.5億で不変。{summary['urban_pressure_double_or_more']}国の都市人口が旧の2倍以上、{summary['urban_half_or_less']}国は半分以下。候補土地人口密度500人/km²以上は{summary['land_density_ge_500']}国（この値だけで危険または不成立と判定しない）。\n\n"
s+='## 人口規模と都市圏の比較\n\n都市圏/生活圏候補の平均目安を25万・50万・100万人と仮置きする三つの感度試験。計算はmax(既存拠点数, ceil(候補都市人口/比較目安))。大都市の人口上限・正式な都市数ではなく、同一都市内部の複数拠点や地方都市への再分配が必要な地域を洗い出すための比較。\n\n|モデル→LIVS|旧都市人口→候補|既存拠点|25万比較|50万比較|100万比較|\n|---|---:|---:|---:|---:|---:|\n'
for id in ['N08','N06','N10','N12','N11','N13','N14','P032','P111','P102','P104','P109','N15','N18','N21','N25','N28','P063']:
 r=next(r for r in rows if r['country_id']==id);v=r['catchment_sensitivity']
 s+=f"|{r['real_model']}→{r['LIVS_name']}|{r['baseline_urban']:,}→{r['candidate_urban']:,}|{r['old_hub_count']}|{v['avg_250000_people']['comparison_count_to_review']}|{v['avg_500000_people']['comparison_count_to_review']}|{v['avg_1000000_people']['comparison_count_to_review']}|\n"
s+='\n全世界の比較拠点数（既存356を下回らない）：'
s+= '、'.join(f"{k}={v['comparison_count']:,}" for k,v in summary['catchment_comparison_totals'].items())+'。新しい都市IDは作成していない。\n'
s+='\n## 合格条件\n- 地形・可住地・水・食料・物流・災害・地権・史的都市形成・産業・住居を再計算し、実際の場所と供給能力を測定。人口は世界5億、都市70%を守る比較候補。\n- 既存の各都市IDと履歴を保存。候補拠点不足は位置計算と都市階層・分散案を作り、行政中心・経済中心・交通圏を区別。\n- 人口密度だけで判定しない。高層都市・低層分散、通勤・交通容量・住宅空地から異なる成立条件を比較し、実地形の検証で不足や失敗を記録。\n- 例えばP063は旧国域1セルで現実モデル人口の適用が不成立、候補から除外し地理検証が必須。N10は水・農地の自然条件と供給を再検証してから街の実体を生成。\n- 遠方の人口・世帯・施設の詳細化は既存共通データ契約と整合し、集約値を直ちに実在リヴや家屋の数と見做さない。\n'
(out/'README.md').write_text(s)
print({k:v for k,v in summary.items() if k not in ['highest_increase_flags','source_geo_flag_counts']})
