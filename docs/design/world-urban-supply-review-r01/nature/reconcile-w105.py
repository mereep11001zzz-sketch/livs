import json,hashlib,numpy as np,os
from pathlib import Path
O=Path(os.getenv('LIVS_W105_OUT',str(Path(__file__).resolve().parent)));C=Path(os.getenv('LIVS_PROJECT_DESIGN','/workspace/scratch/b46886e90ef6/livs-geo-cache/docs/design'));P=Path(os.getenv('LIVS_W105_POP_DIR','/tmp/livs-w105-population'));U=Path(os.getenv('LIVS_W105_URBAN_DIR','/tmp/livs-w105-urban'))
a=json.load(open(O/'WORLD105-natural-audit.json'));pop=json.load(open(P/'country-grid-summary.json'));rows={r['raw_id']:r for r in pop['rows']};val=json.load(open(P/'validation.json'));assert val['failed']==[] and val['checks']['all_172_country_totals_exact'];uv=json.load(open(U/'validation.json'));assert not uv['failed'];nh=json.load(open(U/'local-hubs-for-global.json'))
new={};pp=np.load(P/'population-candidate.npz');print('population fields',pp.files)
atlas=np.load(C/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];idx=json.load(open(C/'world-borders-r01/atlas-review.json'))['id_grid_index']
for id in ['P063','N10','N08']:
 r=rows[id];urban=r['urban'];rural=r['rural'];assert urban+rural==r['population'];mask=atlas==idx.index(id)
 # Check actual W105 numeric grids, not just table.
 assert int(pp['urban_population'][mask].sum()+pp['rural_population'][mask].sum())==r['population']
 ukey='urban_population' if 'urban_population' in pp.files else 'urban';assert int(pp[ukey][mask].sum())==urban
 new[id]={'population':r['population'],'urban':urban,'rural':rural,'water_demand_L_14d':14*(120*urban+80*rural),'calculation':'14*(120*urban + 80*rural), design demand only','source':'WORLD105-GRID-R01 candidate; no actual supply'}
a['P063']['downstream_p063_ledger']['scope']='W101 joined W72/W86 baseline only; historical comparison, not updated W105 counters'
a['P063']['W105_population_and_water_demand_candidate']=new['P063']
for id in ['N10','N08']:
 a[id]['W101_baseline_scope']='previous W72/W86 population, land-use, food and demand design candidates; retained, not W105 totals'
 a[id]['W105_population_and_water_demand_candidate']=new[id]
p=np.load(C/'world-minashiro-r01/island-patch.npz');lo,hi,x0,x1=p['crop']
for h in nh:
 if h['country_id']=='N08':
  y,x=divmod(h['cell_id'],3000);assert atlas[y,x]==idx.index('N08');k=int(p['island_component'][y-lo,x-x0]);assert k==3;dest=next(i for i in a['N08']['R4_island_diagnostic'] if i['island_component']==k);dest['W105_hub_candidate_separate']={**h,'island_component':k,'water_supply_verified':False,'status':'W105 separate candidate only; urban proposal, not adopted or verified water supply'}
a['W105_reconciliation_sources']={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in [P/'country-grid-summary.json',P/'population-candidate.npz',P/'validation.json',U/'local-hubs-for-global.json',U/'validation.json']}
(O/'WORLD105-natural-audit.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n')
p=O/'WORLD105-natural-audit.md';s=p.read_text()
s=s.replace('人口候補189、都市候補ネリヤ130','旧W72人口候補189・都市人口162（中心人口ネリヤ130）')
s=s.replace('14日水需要候補 234,552,640L','旧W86・14日水需要候補 234,552,640L').replace('14日水需要候補 5,058,533,200L','旧W86・14日水需要候補 5,058,533,200L')
s=s.replace('## 合格扱い', '## W105人口候補への照合（旧数値を置き換えず別版）\n')
s+=f'''\n- P063：W105人口203・都市174・地方29。14日水需要試算 {new['P063']['water_demand_L_14d']:,}L。中心都市の実人数や供給の確認ではない。\n- N10：W105人口3,994,103・都市2,327,920・地方1,666,183。14日需要 14×(120×2,327,920＋80×1,666,183)＝{new['N10']['water_demand_L_14d']:,}L。\n- N08：W105人口6,421,704・都市4,872,300・地方1,549,404。14日需要 14×(120×4,872,300＋80×1,549,404)＝{new['N08']['water_demand_L_14d']:,}L。\n- N08島成分3に W105の独立新拠点候補 N08-W105-P01（セル1043560）がある。旧W73拠点とは別の提案で正式採用・水供給確認なし。\n- W105人口グリッドの整数集計と国別台帳は上記3国で一致。需要はゲーム内14日、W59/R4は四季モデル区間の和で異なる時間基準のため実供給過不足を判定しない。\n'''
# Move the original acceptance statement to the final section after updated figures.
s=s.replace('\n- 元参照ラスタ・W65自然フィルター再現、面積・各モデルの量的照合のみ。現地地理、法的領域、食料自給、実取水、実施設は未合格。\n','\n')+'\n## 合格扱い\n- 元参照ラスタ・W65自然フィルター再現、W105人口と面積・各モデル量の照合のみ。法的領域、食料自給、実取水、実施設は未合格。\n'
p.write_text(s);print(new)
