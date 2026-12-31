from pathlib import Path
import csv,json,hashlib,collections
r=Path(__file__).parent; s=r/'source'; p=s/'prior'
def read(path,delim='\t'):
 with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f,delimiter=delim))
def unique(rows,k):
 a={x[k]:x for x in rows};assert len(a)==len(rows);return a
def write(name,rows):
 with (r/name).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def splitwrite(name,rows,n=100):
 for i in range(0,len(rows),n):write(f'{name}-{i//n+1:02}.tsv',rows[i:i+n])
cases=unique(read(r/'chapter-cases.tsv'),'章');chap=unique(read(p/'chapter-routing.tsv'),'経験章')
refs=unique(read(p/'chapter-reference-routing.tsv'),'経験章')
assert set(cases)==set(chap)==set(refs)=={f'{i:02}' for i in range(1,33)}
assert len({x['代表ケースID'] for x in cases.values()})==32
assert all(x['状態']=='未実施' and all(x[k] for k in ['固定入力・操作','正常時の観測','境界比較','異常・拒否時','判定の根拠']) for x in cases.values())
depth=unique(read(p/'depth-trace.tsv'),'詳細度ID');scope=unique(read(p/'scope-trace.tsv'),'R03範囲ID')
idx=unique(read(p/'acceptance-index.tsv'),'case_id');pkg=read(p/'packages.tsv')
assert len(depth)==280 and len(scope)==311 and len(idx)==760 and sum(int(x['extra_integration_cases']) for x in pkg)==66
assert sum(int(x['requirements']) for x in pkg)==379
assert len(read(p/'gap-routing.tsv'))==99
out=[]
for k,x in chap.items():
 d=[z for z in depth.values() if z['章']==k];a=[z for z in scope.values() if z['章']==k]
 assert len(d)==int(x['詳細度ブロック数']) and len(a)==int(x['R03範囲行数'])
 out.append(dict(章=k,章名=x['章名'],代表ケース=cases[k]['代表ケースID'],候補場面=cases[k]['主場面'],主基盤=x['主担当設計窓口'],接続基盤=x['接続基盤（直接参照、依存はDAG）'],参照パック=refs[k]['参照パック'],詳細度数=len(d),範囲数=len(a),状態='代表接続のみ・個別体験の合格未確認'))
write('chapter-coverage.tsv',out)
splitwrite('depth-route',[dict(詳細度ID=k,章=x['章'],採用対象=x['採用対象'],代表ケース=cases[x['章']]['代表ケースID'],主担当=x['章の設計窓口'],状態='章経由の窓口・個別実ゲーム試験未実施') for k,x in depth.items()])
for x in scope.values():
 assert x['章'] in cases and set(x['詳細度ID参照'].split(','))<=set(depth)
splitwrite('scope-route',[dict(範囲ID=k,章=x['章'],詳細度ID参照=x['詳細度ID参照'],代表ケース=cases[x['章']]['代表ケースID'],主担当=x['設計窓口'],状態='章経由の窓口・個別実ゲーム試験未実施') for k,x in scope.items()])
foundation_lanes={'F01':'S08/L07','F02':'S08/L07','F03':'S02/S09/L02/L05','F04':'S01/S02/S06/L03','F05':'S01/S02/S03/S04/L01','F06':'D-NATURE/L01/L05','F07':'S05/L04','F08':'S01/S02/S06/S07','F09':'S07/L03/L05','F10':'S07/S09/L03','F11':'S01/S07/L03','F12':'S06/L03','F13':'S09/L02','F14':'S04/S05/L05/L06','F15':'S06/S07','F16':'S05/L04','F17':'S03/S05/L04/L07','F18':'S08/L05/L07'}
assert len(foundation_lanes)==18
for row in idx.values():assert '未実施' in row['status']
routes=[]
for k,x in idx.items():
 fs=sorted({q[:3] for q in x['requirements'].split(',')})
 assert all(f in foundation_lanes for f in fs),(k,fs)
 routes.append(dict(case_id=k,requirements=x['requirements'],candidate_lanes=';'.join(f'{f}={foundation_lanes[f]}' for f in fs),expected=x['expected'],status=x['status'],scope='基盤単位の候補配置・ケース実行/細分化未完'))
splitwrite('foundation-case-route',routes,80)
write('integration-package-route',[dict(package=x['package'],commit=x['commit'],元個別ケース=x['future_cases'],別統合候補=x['extra_integration_cases'],候補場面=';'.join(f'{f.upper()}={foundation_lanes[f.upper()]}' for f in x['package'].split('-')),状態='既存候補枚数・実行未実施') for x in pkg])
human=unique(read(s/'human115.csv',','),'game_test');sc=unique(read(s/'scene-catalog.csv',','),'scene_id');integ=unique(read(s/'integrated.csv',','),'scenario_id')
assert len(human)==115 and len(sc)==9 and len(integ)==8
assert set(human)=={f'HL-G{n:03}' for n in range(1,116)}
assert all(x['game_execution']=='NOT_RUN' and x['game_pass']=='False' for x in human.values())
for k,x in sc.items():assert int(x['assigned_tests'])==sum(z['scene_id']==k for z in human.values())
for x in integ.values():assert {f'HL-G{n}' for n in x['関連単体ゲーム番号'].split(';')}<=set(human)
splitwrite('human-acceptance-route',[dict(game_test=k,requirement=x['requirement'],scene=x['scene_id'],pre_g5_dependencies=x['pre_g5_dependencies'],input_fixture_and_variation=x['input_fixture_and_variation'],observation_pass=x['observation_pass'],observable_failure=x['observable_failure'],threshold_state=x['threshold_state'],game_execution=x['game_execution'],game_pass=x['game_pass']) for k,x in human.items()],40)
for x in json.loads((r/'source-index.json').read_text()):
 data=(r/x['file']).read_bytes();assert hashlib.sha256(data).hexdigest()==x['sha256']
for x in json.loads((r/'prior-manifest.json').read_text()):assert hashlib.sha256((r/x['file']).read_bytes()).hexdigest()==x['sha256']
dag=json.loads((p/'production-dag.json').read_text());assert len(dag['nodes'])==22 and next(x for x in dag['nodes'] if x['id']=='AUTH')['state']=='not_authorized'
cross=json.loads((p/'cross-verification.json').read_text());assert cross['passed']==cross['count']==62 and cross['product_tests']==0
stats=dict(chapter_cases=32,normal_boundary_negative_design_rows=32,depth_routes=280,scope_routes=311,foundation_nodes=18,foundation_individual_candidates=760,foundation_extra_integration_candidates=66,prior_requirements=379,human_acceptance=115,human_scenes=9,human_integrated_scenarios=8,gate_nodes=22,open_gap_groups=99,source_blob_matches=13,new_product_tests=0,production_authorized=False,scope='structural routing and design only; not individual behavior proof')
(r/'audit-summary.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
print(stats)
