import csv,json,collections as C
from pathlib import Path
p=Path(__file__).parent
def tab(f):return list(csv.DictReader((p/f).open(),delimiter='\t'))
a=json.loads((p/'audit.json').read_text());chains=tab('259-transmission-chains.tsv');records=C.defaultdict(list)
for x in tab('1554-source-record-candidates.tsv'):records[x['region_id']].append(x)
excerpts={x['region_id']:x for x in tab('34-representative-archival-fragments.tsv')}
ranks=tab('259-transmission-route-diagnostics.tsv')
def yr(y):
 y=int(y);return ('環暦前'+str(-y)+'年') if y<0 else ('環暦'+str(y)+'年')
s='''# LIVS　259生活史の史料・年代・伝承経路 R01
2027-01-01 JST。創作世界の設計候補。177国・397拠点・259生活史・各国の前身政体ID・建国改革候補・17文明圏・109生活圏・133補完記録を保持。環暦2301年から開始、365日・12か月・7日週・四季・実時間3時間05分/世界日。全地域の歴史と同一の暦基準で記録する。国家の実在確定・実装・正式史としての採用は行わない。

## 1. 259生活史を物語と記録につなぐ
先行259生活史の個別に執筆した生活・交換・慣習本文を引き継ぎ、役割・史料題・記録内容・検証条件・候補年・出所の関係を6種類の史料として具体化。1,554史料の**設計候補**を作成。1,554史料の完全な独立史料原文を手書きして実在させた、という意味ではない。34代表ケースには独自の対照断片も執筆。
- 1：初期生活の物的痕跡／口承候補。当時の文字の存在、物の年代を確定しない。
- 2：地域交換記録候補。実際の物流・契約・物・数量を確定しない。
- 3：地域慣習の規約・当番・利用記録候補。当時の制度や土地所有の真偽とは別。
- 4：独立対照・異議史料候補（259件）。別当事者の資料を探す。写しを独立証拠にしない。
- 5：後代の対照編纂候補（259件）。原本・写し・版を区別し、どの時期まで原本が存在したか、編纂者の個人ID・所有・保管履歴は未確定。
- 6：前身政体側の受領照会候補（259件）。受領と採択、立法、国家成立は別。受領を既存政治改革の確定原因としない。候補年を前身政体の成立候補年より後、現代国家版改革・成立候補年より前へ配置。
原史料の実際の作者、発見場所、作成年、時代の言語、由来、独立性を個別に未確認とする。候補年と資料の作成年欄を区別。近代のLIVS言語名称候補はプレイヤー理解用の参照で、古代言語の実在・継承とは別。
年代：CV17×3=51件の既存年案を変更なし。残り242×3=726件の既存年代幅から、各候補年代の探索窓内のシナリオ用年を選択。暦の順序・先行出来事と後代の編纂の順序・前身政体の受領可能時期を数値チェックした。具体年は証拠から推定した測定値ではなく、再現可能な候補配置。人工的に exact day を設定して史料の日付を捏造しない。原本探索窓も保存する。
旧95世界史イベントおよび16交流・橋接続記録を維持。CV17の17後代イベント（E4）は古い前身政体成立の原因として逆流させない。EX06とCAL02の同年順序は依然未確定。
1554の候補関係（独立反証記録は原本の派生とはしない／編纂の参照／受領の参照／改革への文脈候補）について年月順を検査。すべて候補の年代の整合であり、史料の実在の証明ではない。

## 2. 現代地理を利用した伝承経路の照合
259生活史の参照地点→現代政府所在地候補、実際の古代前身政体の首都・領域・道ではない。
W108の現代候補国域とHstrict標高を固定し、国家ごとの現代国域内を上下左右4近傍の陸経路として診断。世界半径1,250km、等面積4.363km²セル。元の159?ではなく259記録すべてを参照する。6国の新T6補足地点は別参照として用い、旧地点をそのまま保存。5政府所在地は先行の最終設計候補を参照、172はW105政府候補座標。国域内に限る検査は古代国境を仮定して行うものではない。
- 229記録：国内6%の現代陸形状。
- 6記録：国内6%陸フィーダー＋既存海形状の候補。接岸条件・港・船・時期未検証。
- 16記録：12%の現代陸形状のみ。
- 2記録：陸接続だけ、6/12%形状なし。
- 6記録：現代国域内形状または島の接続条件が成立しない（同一陸塊4／島2）。
合計281照会×3条件＝843ケース。783形状の所有領域・上下左右接続・各辺距離・斜度・終点を独立再計算。海形状は前段で照合済みの現代候補を参照。直角状の線は格子形状であり、実道路の予定線ではない。
8国のT6地点は未確定のまま。経路があるだけで居住・水源・貿易・歴史伝承を合格にしない。
'''
s=s.replace('元の159?ではなく259記録すべてを参照する。','259記録すべてを参照する。')
for x in ranks:
 if x['shape_status'] not in ('domestic_grade06_shape','mixed_grade06_plus_open_ocean_shape') or x['source_location_status']=='T6_unresolved_countrywide':
  s+=f"- {x['country_id']} {x['name']}：{x['shape_status']}。現代形状距離{x['shape_distance_km'] or 'なし'}km。{x['source_location_status']}。\n"
s+='''

## 3. 34の代表的な史料断片（創作・独立資料の候補）
下面の断片はあくまでもLIVSの史料候補の記述例。物語で探索・解釈・異論を楽しめることを目指す。地域史の異なる当事者の記憶が一致しないことも保持し、いつでも一つの正史に自動統一しない。
'''
for x in excerpts.values():
 s+=f"""
### {x['name']}（{x['region_id']}）
慣習案（{yr(x['practice_year'])}）: {x['practice_excerpt_draft']}
対照資料案（{yr(x['counter_year'])}）: {x['counter_excerpt_draft']}
"""
s+='''

## 4. 全259個別史料カード
初期生活、地域交流、慣習、対照・異議、後代編纂、政体側の受領照会の六候補。相互の出所・年代・主体の食い違いがあれば保存し、未見の原本を勝手に復元しない。詳細台帳に現代参照座標・前身政体ID・各源候補IDを保持。
'''
for x in chains:
 s+=f"""
### {x['region_id']} {x['name']} → {x['country_id']} {x['predecessor_name']}
- 伝承内容候補：{x['practice']}
- 保存・管理候補：{x['custodian_chain']}。個人ID・実資料の所在は未確定。
- 年代：{yr(x['phase_1_year'])} → {yr(x['phase_2_year'])} → {yr(x['phase_3_year'])}、編纂{yr(x['recension_year'])}、前身成立{yr(x['predecessor_start_year'])}、受領{yr(x['receipt_year_candidate'])}。国家版移行{yr(x['modern_regime_year'])}。年の候補のみ。
- 現代地理照合：{x['route_conditions']}。候補形状{x['current_shape_distance_km'] or 'なし'}km。現代政府所在地の座標を古代の首都としない。
"""
 for y in records[x['region_id']]:
  s+=f"  - {y['record_id'].split('-SRC-')[1]}｜{y['title']}（{y['event_year_label']}の候補）: {y['content_candidate']}。条件: {y['evidence_condition']}。\n"
s+='''

## 5. 次工程
現在は創作世界の設定整合・証拠設計。実際の古代地形、水源・自然、建築・食料・土地、年代、交通・人物の行動による歴史成立を検証していない。残る8国の生活地点は先行の条件のまま。次は177国の国内制度・法律、文化、国際制度の適用条件を監査し、設計の不足項目を優先順位付けする。
ZIPは史料台帳、259伝承・接続案、777年代候補、34断片、843地理比較結果、783経路形状の全セル、原本と再現コードを同梱。python livs-history-transmission-r01/build.py、python draw.py、python report.py。NumPy、SciPy、Pillow、g++（C++17）。入力原本SHA256は別表で確認。中間の実行ファイル・生配列は再計算で生成、ZIPには含めない。
'''
(p/'LIVS-259-history-transmission-review.txt').write_text(s)
(p/'README.md').write_text(s.split('## 4. 全259個別史料カード')[0]+s[s.index('## 5. 次工程'):])
