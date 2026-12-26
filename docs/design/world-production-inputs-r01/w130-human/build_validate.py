"""WORLD130 design-only human test specification compiler and strict structural audit."""
import csv, pathlib, json, hashlib, collections, copy
P=pathlib.Path(__file__).parent
SOURCE_SHA='e55d3f06fa900557832c38ad6b18a3dc0f57f37a'
source=list(csv.DictReader((P/'source-acceptance.csv').open()))
ext={}
for line in (P/'case-extensions.tsv').read_text().splitlines():
    key,stim,fail=line.split('\t')
    assert key not in ext
    ext[key]=(stim,fail)
# minimum test scene, prerequisite. Full-game acceptance always requires integrated G5.
domain={
'H01':('S01','G2a-P1-3+G2b+G3+E2','P05;P07;P08','部位ごとの生理/能力・身体版・時刻・活動/休息イベント列・画面、必要時3D'),
'H02':('S04','G2a-P1-3+G2b+G3+G4+E2','P02;P03;P07;P08','年齢/生物時間/個体/家族ID・形状/能力版・成長履歴、4面+局所/断面・画面'),
'H03':('S05','G3+E2','P03;P05;P06;P07;P08','各個体の観察/信念/意思/関係版・合意・出来事、両視点画面'),
'H04':('S06','G2a-P1-3+G2b+G3+E2','P04;P05;P06;P07;P08','技能/知識の版・資材/設備/成功失敗・経験履歴・操作映像'),
'H05':('S02','G2a-P1-3+G2b+G3+E2','P02;P04;P05;P07;P08','時刻付き入力・姿勢/関節/接触/力・実物IDと状態・Outcome・操作映像'),
'H06':('S03','G2a-P1-3+G2b+G3+G4+E1+E2','P03;P04;P05;P08','編集入力/draft/正本版・素材ID・同一原本各方向/局所/接触動画・履歴'),
'H07':('S05','G3+G4+E2','P03;P05;P06;P08','刺激源・観測位置/遮蔽・認識/知識・音声/字幕・両視点'),
'H08':('S07','G3+E2','P02;P03;P04;P05;P06;P07;P08','実物/個体/組織/場所ID・契約/権限・予約/在庫・金額通貨別台帳・状態/画面'),
'H09':('S08','E0+E1+E2','P02;P03;P05;P06;P07;P08','ビルド/設定/個体/世界/操作権版・時刻/確定イベント/セーブ・多視点画面')}
special={
 '002':'S01','003':'S01','004':'S05','005':'S07','009':'S01','011':'S06','020':'S04','022':'S03','024':'S02','026':'S05','027':'S01','030':'S01','031':'S01','035':'S02','036':'S05','044':'S08','045':'S02','046':'S06','047':'S01','049':'S07','050':'S03','065':'S02','067':'S04','073':'S07','075':'S06','076':'S07','080':'S05','082':'S02','083':'S09','086':'S07','089':'S07','090':'S08','091':'S08','092':'S02','093':'S02','100':'S08','112':'S08','113':'S08','114':'S08','115':'S08'}
scenes={
'S01':'住宅・休息室・診療室（ベッド/台所/浴室、測定設備）',
'S02':'24×14m歩行/接触試験場（平地/坡道/段差/椅子・荷物）',
'S03':'鏡・試着・編集室（測定基準、作風原画、衣服/髪/皮膚）',
'S04':'世帯と複数年齢の生活室（保存点/成長設定/同親家族）',
'S05':'会話と感覚の場（遮蔽物・視野・音源・複数個体）',
'S06':'学校・小工房（課題/道具/材料/指導者/資格）',
'S07':'代表街区（住宅・店舗・職場・公共サービス、契約と台帳）',
'S08':'同一試験街区の起動・設定・別世界・再接続（2以上クライアント）',
'S09':'街区と近隣交通（徒歩/駅/運休/代替、身体差と支出）'}
assert set(special.values())<=set(scenes)
rows=[]
for a in source:
    k=a['game_test'][-3:]
    s,d,ct,e=domain[a['domain']]
    s=special.get(k,s)
    if k in ('082','083','092','093','024','025','062','064','065'):
        d='G2a-P1-3+G2b+G3+E2'
    if k in ('020','022','034','035','036','050','051','067','069','070','072'):
        d='G2a-P1-3+G2b+G3+G4+E2'
    if k in ('024','025','030','041','042','046','058','064','076','078','079','100','101','103','104','105','106','107','108','109','110','111'):
        ct=';'.join(sorted(set(ct.split(';')+['P04'])))
    if k in ('083','098','099','100','112','113','114','115','091'):
        ct=';'.join(sorted(set(ct.split(';')+['P02','P03','P05','P08'])))
    stimulus,fail=ext[k]
    rows.append({**a,'source_commit':SOURCE_SHA,'scene_id':s,'scene':scenes[s],'pre_g5_dependencies':d,'world130_contract_refs':ct,
        'input_fixture_and_variation':stimulus,'observation_pass':a['expected'],
        'observable_failure':fail,'instrumentation':e+'；元台帳証拠：'+a['evidence'],
        'common_evidence':'固定ビルド/資産/規則/世界設定/seed/初期saveハッシュ/個体ID、全入力と時刻、対照/負例/再実行のログと画像/映像、次状態と再読込比較、レビュー氏名・日付',
        'threshold_state':'設計済み・試験前に該当実測閾値/入力原本/環境版を固定（未確定は未実施）',
        'binary_fail_limit':'列挙した禁止結果・ID重複/無断変更/取り違えは0件（物理数値許容差は別定義）',
        'acceptance_gate':'G5実ゲーム（WIN/PERF別）','game_execution':'NOT_RUN','game_pass':False})
def audit(candidate):
    issues=[]
    if len(candidate)!=115: issues.append('count')
    keys=[r['game_test'] for r in candidate]
    if len(set(keys))!=115 or set(keys)!={f'HL-G{i:03}' for i in range(1,116)}: issues.append('ids')
    expected={r['game_test']:r for r in source}
    for r in candidate:
        if r.get('game_test') not in expected: continue
        old=expected[r['game_test']]
        if any(r.get(k)!=v for k,v in old.items()): issues.append('source_change')
        if r['game_pass'] is not False or r['game_execution']!='NOT_RUN' or r['status']!='未実施': issues.append('fake_pass')
        if r['acceptance_gate']!='G5実ゲーム（WIN/PERF別）': issues.append('gate')
        if r['pre_g5_dependencies']=='' or r['scene_id'] not in scenes: issues.append('dependency_scene')
        if not set(r['world130_contract_refs'].split(';'))<={f'P{i:02}' for i in range(1,9)}: issues.append('contract')
        for k in ('input_fixture_and_variation','observable_failure','instrumentation','threshold_state','common_evidence'):
            if not r[k].strip(): issues.append('empty_'+k)
    return sorted(set(issues))
assert not audit(rows)
tests={}
for name,fn in [
 ('duplicate',lambda q:q.append(q[0])),
 ('missing',lambda q:q.pop()),
 ('fake_pass',lambda q:q[0].update(game_execution='PASS',game_pass=True)),
 ('wrong_source',lambda q:q[0].update(requirement='HL-F02')),
 ('erase_failure',lambda q:q[0].update(observable_failure='')),
 ('bad_scene',lambda q:q[0].update(scene_id='S99')),
 ('bad_contract',lambda q:q[0].update(world130_contract_refs='P10')),
 ('synthetic_gate',lambda q:q[0].update(acceptance_gate='G2a artificial'))]:
    q=copy.deepcopy(rows);fn(q);tests[name]=audit(q);assert tests[name],name
assert len(ext)==115
assert len({r['input_fixture_and_variation'] for r in rows})==115
assert len({r['observable_failure'] for r in rows})==115
with (P/'acceptance-r02.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
with (P/'scene-catalog.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['scene_id','fixture_scope','assigned_tests','status'])
    for s,v in scenes.items():w.writerow([s,v,sum(r['scene_id']==s for r in rows),'設計候補・未制作'])
result={'source_commit':SOURCE_SHA,'source_csv_git_blob_sha1':hashlib.sha1(b'blob '+str((P/'source-acceptance.csv').stat().st_size).encode()+b'\0'+(P/'source-acceptance.csv').read_bytes()).hexdigest(),
 'total':len(rows),'design_structure_valid':True,'domain_counts':dict(collections.Counter(r['domain'] for r in rows)),
 'scene_counts':dict(collections.Counter(r['scene_id'] for r in rows)), 'negative_structural_tests':tests,'actual_game_pass':0,'actual_game_run':0,
 'scope':'CSV design compiler and negative checks only; no gameplay or physical validation'}
(P/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
