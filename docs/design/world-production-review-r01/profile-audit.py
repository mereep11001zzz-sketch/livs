import csv, json, pathlib, re, hashlib, sys
root=pathlib.Path(__file__).resolve().parent
# Inputs are exact published W139/W142/W143 files. For external replay, supply their directory.
inp=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else root/'input'
def read(n): return list(csv.DictReader((inp/n).open(encoding='utf-8-sig')))
cat=read('catalog-status.csv'); roles=read('assignment.csv'); decisions=read('decision-coverage.csv')
assert len(cat)==len(roles)==125
role={x['ID']:x for x in roles}
ids={x['id'] for x in cat}
assert len(ids)==125 and ids==set(role)
# Profiles refer to the eight reference types. Primary reference format and state-specific specimens supplement image references.
profiles={
'R01':('アート・原画・視覚検査','01 02 04 05 06 07 08','同一対象の独自原画、統一照明、異なる対象間の作風、全周・局所・別角度、目視判定'),
'R02':('原資料・プロセス・品質保証','04 07 08','出典・版・権利・再現入力、比較条件、保存原本・失敗対照・未知ケース・再利用記録'),
'R03':('人体・生物の形状','01 02 03 04 05 06 07 08','同一個体の全周・上下・局所・内部断面、支持構造、寸法、個体差、動作・接触'),
'R04':('衣類・体表・素材','01 02 03 04 05 06 07 08','単体・着用・表裏・パターン・縫合・素材、体格差と変形・濡れ・接触、着脱・保存'),
'R05':('形状表現・資産品質・描画','01 02 03 04 05 06 07 08','座標・編集形式・曲面・法線・LOD・材質・可視と衝突の共通原本、外観と性能の対照'),
'R06':('物・建築・交通・機構','01 02 03 04 05 06 07 08','実寸・部品・断面・内部・材質・接続・施工・製作・利用、自由編集と機能成立'),
'R07':('地理・地形・気象・生態','02 03 04 05 06 07 08','地図・標高・地質・観測時系列、季節・流量・熱・生態分布、保存則・地域差'),
'R08':('操作・UX・視点・実機','01 02 04 06 07 08','画面・入力・カメラ・状態遷移・音/視覚代替・操作パターン、フレーム時間と実機'),
'R09':('物理・運動・変形','02 03 04 05 06 07 08','位置・関節・接触・応力/力・動作時系列、解析値・独立計測、エネルギー・収束など'),
'R10':('世界状態・時間・データ・分散','04 06 07 08','永続ID・時間・権限・イベント履歴・状態遷移・障害・並行操作・保存再開、再現ログ'),
'R11':('生活・自律・社会・経済','03 04 06 07 08','行動・身体/施設/物の成立条件・履歴・個体差、取引・資源・制度・時系列・反例'),
'R12':('文化・歴史・文字・ブランド','01 02 03 04 05 06 07 08','現実のモデルとLIVS独自性、原資料、地域史、文字と音、商品全周・包装・店舗・利用'),
'R13':('音響・声・音楽','04 05 06 07 08','合法な観測・オリジナル目標、空間/材質・発音・時間波形・周波数・知覚、実機聴感'),
'R14':('基盤・配布・性能','04 06 07 08','仕様・環境・ビルド・負荷・メモリ・応答・復旧・互換、再現可能なベンチマーク'),
}
# Explicit primary profile per capability. Other profiles may apply depending on concrete task.
groups={
'R01':'V01 V03 V04 V05 V06 V07 V11 V12',
'R02':'V02 P01 P02 P03 P04 P05 P06 P07 P08',
'R03':'M02 M03 M04 M05 M06 M07 M08 M15 M16 M17',
'R04':'V10 M09 M10 M11 SW55',
'R05':'M01 M12 M14 M25 E02 E03',
'R06':'M18 M19 M20 M21 M22 SW19 SW20 SW21 SW22 SW23 SW24 SW25',
'R07':'M23 M24 SW10 SW11 SW12 SW13 SW14 SW15 SW16 SW17 SW18 SW44 SW48 SW49 SW50 SW51',
'R08':'V08 E04 E13',
'R09':'M13 E06 E07 E08 E09 E10',
'R10':'E05 E15 E16 E17 E18 E21 SW01 SW02 SW03 SW04 SW05 SW06 SW07 SW08 SW09 SW43 SW46 SW56 SW59',
'R11':'E14 SW26 SW27 SW28 SW29 SW30 SW31 SW32 SW33 SW34 SW35 SW36 SW37 SW38 SW45 SW53 SW54 SW57 SW58',
'R12':'V09 SW39 SW40 SW41 SW42 SW47 SW52',
'R13':'E11 E12',
'R14':'E01 E19 E20',
}
mapping={}
for prof, vals in groups.items():
 for k in vals.split():
  assert k not in mapping,k
  mapping[k]=prof
assert set(mapping)==ids, (ids-set(mapping),set(mapping)-ids)
rows=[]
for c in cat:
 k=c['id'];a=role[k]; p=mapping[k]; name,types,ref=profiles[p]
 assert a['必須合格条件']==c['acceptance'] and a['下流依存条件']==c['dependencies']
 assert a['限定認定（従来）']==c['limited_qualification']
 rows.append([k,c['name'],a['主担当'],a['独立検証担当'],p,name,' '.join('REF'+x for x in types.split()),ref,c['dependencies'],c['acceptance'],c['broad_status'],c['limited_qualification'],c['current_lane'],'対象単位の参照実物・完備性は別途照合必要'])
def write(name,headers,rows):
 with (root/name).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(headers);w.writerows(rows)
write('全125能力参照対応.csv',['能力ID','名称','主担当','独立検証','参照プロファイルID','参照プロファイル','必要参照種別の初期候補','参照入力例','既存依存','既存必須合格条件','既存状態','既存限定認定','W142での試験範囲','参照実物状態'],rows)
assert len(decisions)==329 and len(set(x['decision_id'] for x in decisions))==329
decrows=[]
for x in decisions:
 ks=re.findall(r'(?:SW|V|M|E|P)\d+',x['candidate_ids']);assert ks and set(ks)<=ids
 ps=sorted(set(mapping[k] for k in ks))
 decrows.append([x['decision_id'],x['source_path'],x['source_line'],x['decision'],' '.join(ks),' '.join(ps),' '.join(sorted(set(role[k]['主担当'] for k in ks))),x['verification_direction'],'設計対応済み／実物証拠は別審査'])
write('既存329決定参照対応.csv',['決定ID','出典パス','行','決定内容','能力候補','参照プロファイル','主担当','既存の検証方針','状態'],decrows)
report={'input_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(inp.iterdir()) if p.is_file()},'capability_count':len(rows),'unique_roles':len(set(a['主担当'] for a in roles)),'reference_profiles':len(profiles),'decisions_count':len(decrows),'unique_mapped_decisions':len(set(x[0] for x in decrows)),'unassigned_capabilities':[],'unmapped_decisions':[],'existing_limited_qualifications':sum(bool(c['limited_qualification']) for c in cat),'new_certifications':0,'limitation':'既存の329決定台帳と125能力の全件対応のみ。全ユーザー発言の完全抽出、参照実物の全件合格、ゲーム完成を保証しない。'}
(root/'対応検査.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False))
