from pathlib import Path
import json
P=Path(__file__).resolve().parent
R=json.loads((P/'SOURCE-LOCK.json').read_text())['rows']
# Use stable short names, then resolve to exact canonical pinned source entries.
S={r['repo'].split('/')[-1].lower():r for r in R}
S['simpy']={'repo':'PyPI/SimPy 4.1.2','state':'CPU_PACKAGE_ACQUIRED_TESTED','source_commit':None}
table=[
('日常生活','ajian-motion joltphysics recastnavigation material-maker trimesh','生活体験の物体ID・動作・時間・結果は独自'),
('住宅・拠点','freecad manifold cinematic-city-blender recastnavigation meshoptimizer','住宅の所有権・建具・寸法は独自'),
('家族・人間関係','ajian-motion ink icu mesa sqlite','関係・意志・家系・同意は独自'),
('人生・成長','human-muscle-rig gait-motion-lab opensim-core mesa sqlite','生涯成長と年代・生活歴は独自'),
('健康・身体','opensim-core mujoco scikit-fem gait-motion-lab tawawa_engine','実測適合・本人操作・医療制度は別'),
('学習・教育','ajian-motion scikit-learn mesa ink sqlite','教育、技能と成長の個別因果は独自'),
('仕事','solidcraft ajian-motion or-tools joltphysics simpy','仕事内容と成果・制度は独自'),
('商業','sqlite nlohmann/json simpy or-tools material-maker','物理店舗・資産・契約を独自結合'),
('企業','mesa or-tools openfisca-core pandas sqlite','企業制度・雇用・財務を独自'),
('研究・製品開発','cadquery solidcraft sculta manifold scikit-fem','物理材料試験・製品仕様は独自'),
('製造・資源・物流','joltphysics freecad or-tools simpy osrm-backend','有限在庫・製造工程・仕入れ実証'),
('農林水産','lpy plantgl adel aquacrop virtual_ecosystem pysheds','全種の生態・収穫・季節供給は独自'),
('金融','openfisca-core mesa pandas scipy sqlite','貨幣・税・負債・金融契約は架空世界設計'),
('建築・都市','cinematic-city-blender freecad manifold infinigen recastnavigation','都市の固定地理・現地文化・施工は独自'),
('ファッション','blender-skills materialx material-maker positionbaseddynamics','服の寸法・布特性・身体接触は独自'),
('家具・インテリア','manifold cadquery joltphysics meshoptimizer blender-skills','可動機構・物体接触・座る行為の結合'),
('乗り物','freecad solidcraft joltphysics sumo tracy','車両固有物理・操作・学習と結果は独自'),
('音楽・芸術','miniaudio opus lmms ffmpeg fframes','原創/許諾素材のみ、音響物理別'),
('デジタル','three.js playwright i18next icu sqlite','世界内サービスの権威と個人情報は独自'),
('イベント','cinematic-city-blender ajian-motion fframes or-tools','人物状態・イベント運営・時刻・権限は独自'),
('スポーツ','gait-motion-lab opensim-core joltphysics meshoptimizer','競技別運動・技能・実測は別'),
('交通・移動','recastnavigation sumo osrm-backend or-tools joltphysics','交通規則・共有世界・時間・運転操作独自'),
('旅行・観光','cesium infinigen blender-skills osrm-backend','移動・施設・宿泊と制度は独自'),
('自然・アウトドア','infinigen plantgl virtual_ecosystem pysheds icepack','物理環境・自然資源・季節の成立は独自'),
('動物Livとの共生','virtual_ecosystem mesa mujoco positionbaseddynamics','種別身体・感覚・学習、福祉は独自'),
('娯楽・趣味','blender-skills ajian-motion ffmpeg miniaudio','原創/許諾作品と日常の活動を接続'),
('組織','sqlite openfisca-core mesa ink or-tools','権限・意思・組織史は独自'),
('行政・国家政治','openfisca-core pandas sqlite or-tools cesium','架空国家・法律・財政・住民生活への効果は独自'),
('犯罪・司法・安全','sqlite nlohmann/json ink recastnavigation','ゲーム内の状態/権限/事件履歴のみ。現実犯罪・武器技術対象外'),
('地域・環境','plantgl virtual_ecosystem pypsa pandapower wntr epanet','資源収支と地域経済・住民史は独自'),
('世界創作・人生','infinigen proj icu zstd sqlite flecs','177国・年代・分岐・5億人の同一性は独自'),
('装備・所持','trimesh manifold meshoptimizer sqlite','非機能的な架空ゲーム外観・有限物体/所有/収納のみ'),
]
rows=[]
for i,(title,names,gap) in enumerate(table,1):
 names=names.replace('nlohmann/json','json').split()
 xs=[]
 for n in names:
  if n not in S:raise Exception(n)
  r=S[n];xs.append({'repo':r['repo'],'state':r['state'],'source_commit':r['source_commit']})
 rows.append({'chapter':i,'title':title,'candidates':xs,'remaining_independent_design':gap,'production_authorization':False})
f=[{'foundation':f'F{i:02}','candidates':[{'repo':r['repo'],'state':r['state']} for r in R if f'F{i:02}' in r['foundations']],'production_authorization':False} for i in range(1,19)]
assert len(rows)==32 and len(f)==18 and all(x['candidates'] for x in rows+f)
(P/'COVERAGE.json').write_text(json.dumps({'chapters':rows,'foundations':f,'scope':'acquisition coverage only; gaps remain open','prior_99_gap_closed':0,'new_skill_recognized':0},ensure_ascii=False,indent=2)+'\n');print('coverage',len(rows),len(f))
