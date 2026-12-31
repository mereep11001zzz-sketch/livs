from pathlib import Path
import csv,json,collections
p=Path(__file__).parent
def tab(x):return list(csv.DictReader((p/x).open(),delimiter='\t'))
def jj(x):return json.loads((p/x).read_text())
a=jj('audit.json');char=jj('13-charter-texts.json');curr=jj('6-shared-currency-charter-texts.json');members=tab('40-currency-member-schedules.tsv');treaty=jj('15-treaty-texts.json')
s='''# LIVS 国際関係・条約・共同通貨・国際機関 R01
2027-01-01 JST。国際制度の具体化・設計候補。環暦2301年、1年365日、12か月、1週7日、四季、世界1日=実時間3時間05分。国は177固定、生活史259記録、397拠点、国名・国境・通貨ID・既存国家成立候補年を変更しない。
固定W130 ee9915224f9f28dfdd195f54ce4dc89c84675bfeに含まれるWORLD84国際機関（7世界機関、6地域協議会、6共同通貨候補組織）、WORLD75の通貨台帳・6通貨圏、359二国間協議候補をGit blob SHA-1で取り直して照合。既存原本を上書きしない。
本資料の創設・加盟・批准・発効・発行の日付はLIVS世界史の設計案であり、正式歴史・法貨・実運用・施設・資金・人口容量・実際の国交が成立したという意味ではない。

## 1. 全体イメージ
世界機関・地域協議会・共同通貨発行者・個別協定を混ぜない。
- 7世界機関：各テーマの協力、交渉、規格、援助。国内法に自動的に優先せず、単一の世界政府を作らない。
- 6地域協議会：地理的な招待候補は従来172国維持＋5国のRF02招待案。地理ラベル177国とは別軸。地域外・複数機関への参加、離脱も可能。
- 6共同通貨：40国の旧参加候補・通貨名を保持、137国は独自通貨案。通貨コード143件。5候補通貨の国際決済利用も別契約であり、世界共通法貨ではない。
- 370組の国際協議候補（旧359＋11新接触候補）。327組の現代陸接触のうち旧316すべて保持、追加11。28,180格子接触辺を独立再計算。隣接は国境通過権・友好・歴史的国交の証拠ではない。
- 15の個別協議イベントを固有本文候補に展開、105署名／国内承認／批准／発効候補記録を設計。二国の当時の国家版が成立している候補年の後に配置。古代地域主体の交流16記録と近現代の国際条約を混同しない。

## 2. 世界7機関・地域6協議会
個別の憲章本文案、創設協議国、本部の既存政府所在地候補、開始年、権限、議会・委員会・事務局、投票と予算の成立条件を設定。名称IDは原本を保持。
議決は共同事務を処理する3分の2案が基本。加盟の国内承認・条約・国家の権利は当事者の明示的な批准で別処理。加盟国の代表者は実リヴの任命と権限が必要。予算は実職員・施設・契約・備蓄等の承認額の積上げ。拠出候補は50%均等 + 50%確認済み財政能力按分、各国の承認を要求。税率や予算額は実経済モデルと権限が未確定なので固定しない。
'''
for x in char:
 s+=f"""
### {x['organization_id']} {x['name']}（{x['title']}）
- 協議開始{x['proposed_opening_year']}年、署名案{x['signing_year_candidate']}年、最早発効候補{x['minimum_effective_year_candidate']}年。創設協議候補国：{'、'.join(x['founder_negotiation_candidates'])}。本部候補：{x['headquarters_country_candidate']} {x['headquarters_seat_candidate']}（既存所在地参照）。
- 目的・権限：{x['mandate']}
- 組織：{x['structure']}。決議：{x['voting_rule']}。
- 財源条件：{x['operational_budget_categories']}。
- ゲーム内体験：{x['player_experience']}。
"""
s+='''

## 3. 177国の参加候補
WORLD84の環界協議会は全172国に参加の候補を与える、その他6機関は参加・オブザーバー・招待という旧プロファイルを保持。世界7機関×177国＝1,239件（旧1,204件そのまま、5国分35件の個別案を追加）。参加案と実加盟は別。オブザーバーは投票できない。各国の現行統治形態ごとに批准権限の経路を設定。RFの旧172招待をすべて維持、地理で所属や政治的加盟を自動変更しない。新5国はRF02への招待候補だけを追加。
'''
for x in tab('5-new-country-international-rationales.tsv'):
 s+=f"- {x['country_id']} {x['name']}：{x['individual_reason']}。RF02招待候補、独自通貨{x['currency_code']}維持。\n"
s+='''

## 4. 6共同通貨と40国の国内批准
共同通貨の発行主体IDを原本から維持し、協議時期・試験清算・発行予定日を個別候補に設定。40国すべての国別国内承認・批准候補年は、各国の現代国家版成立年より後／共同清算試験より前。発行は同一本文版、全参加合意、清算試験、準備・換算、承認済み資金・実支払能力が揃う時に限る。旧172国の138コード、追加5の独自通貨を含む143コード。未批准国は法貨の成立なし。
'''
for x in curr:
 s+=f"""
### {x['name']}（{x['code']} / {x['currency_id']}）
- 歴史案：{x['history']}。
- 交渉{x['negotiation_year']}年 → 試験清算{x['clearing_trial_year']}年 → 発行候補{x['issue_target_year']}年。本部候補：{x['headquarters_seat_candidate']}、発行主体{x['issuer_id']}。
- 統治：{x['authority']}。優先：{x['priority']}。
"""
 for y in members:
  if y['currency_id']==x['currency_id']:s+=f"  - {y['country_id']} {y['name']}：国内承認{y['domestic_approval_candidate_year']}年、批准{y['ratification_candidate_year']}年候補。{y['individual_accession_issue']}。\n"
s+='''

共同通貨利用の例：ルミエルの1884年国内市場統一候補は国内改革。2140年エルセラ発行候補とは別。共通通貨を使っているだけでは、どちらの住民も国境を自由に通過できることにならない。商売の契約価格・支払い資金・交換レート・輸送・関税・適用権利は別々に照合。既存契約や資産が移行で消滅しない。世界の通貨価値や為替相場をこの段階で決めない。

## 5. 15条約の個別本文案・日時の条件
前回のBIL-DRAFT-01〜15の会議年を維持。翌年4月1日署名候補、2年後7月1日国内承認候補、3年後10月1日批准候補、4年後1月1日を最早発効候補として比較用の仮日程を用意。両国の実際の国家版、本文ハッシュ、代表権限、各国の国内承認、双方批准、発効時刻、個別施設・実資金等が揃わない限り条約は効かない。同じ会議年に同じ条件が成立したことにしない。国ごとの実史料が得られれば日程を精密化する。
'''
for x in treaty:
 aa,bb=x['parties'];s+=f"""
### {x['treaty_id']} {x['name']}（{aa}↔{bb}）
- 協議候補{x['discussion_year']}年。最早発効候補{'-'.join(map(str,x['earliest_effective_candidate_date']))}。
- 当事者A：{x['perspective_a']}。B：{x['perspective_b']}。
- 対象：{x['scope']}。
- 実施条件：{x['performance_conditions']}。
- 適用限界：{x['limitation']}。
"""
s+='''

## 6. 古代交流16記録
14旧交流と2橋接続候補を維持。Hstrict現代地形の参考経路：陸地形6%条件で9件、2件は形状なし（EX01、EX06）、海形状候補5件。現代の経路形状から古代の交通手段や実交流を確定しない。EX06と環暦成立の同年候補は依然として因果・日付の照合が必要。
'''
for x in tab('16-historical-exchange-audit.tsv'):
 s+=f"- {x['exchange_id']} {x['from_region']}→{x['to_region']}：{x['description']}。{x['legacy_year'] or '橋接続候補 '+x['bridge_relative_year_candidate']}。現代形状 {x['modern_shape_status']} / {x['modern_shape_distance_km'] or 'なし'}km。\n"
s+='''

## 7. 共通基盤との連動・監査
F01/F02：条約ID、版・ハッシュ、各日時、権限の有効性、イベント順、過去保存。F03/F09：国・物・法人・資金・権利と実行主体、徴税権は別。F07/F08：外交の事実とリヴが理解した情報、署名意思、選択委任。F10/F13：輸送物資・在庫・費用と到達手段を個別に保全。F14/F15/F18：外交組織・人的判断、教育・サービス・人口・共有世界の一貫性。
164件の合成契約チェック一致。各15条約で署名だけ、片方批准、本文不一致、発効前、権限不足、発効条件を比較。６通貨案で片方欠落、準備金不足、清算失敗、誤った発行者、誤本文、日付条件。観察者投票・共通通貨だけの関税優遇・入国許可だけの実移動・救援在庫保全・離脱過渡契約を個別試験した。実ゲームや実際の国際法の検証ではない。
正式な組織・加盟国・条約の発効・共同発行法貨・機関の本部施設／予算は0件（候補を記録）。国際関係が実装されていない状態で、存在や運用を仮って承認しない。
次は259生活史の伝承・史料・年代・接続経路を補完する、国別制度と国際協定の適用条件の全体監査、または8国の細地形、水源、供給条件の検証設計。
## 再現
同梱データは採用前候補。固定Git原本6点のblob SHA1、前段台帳のSHA256、派生表の再計算一致を確認。python livs-international-design-r01/build.py、続いて draw.py と report.py。実際の世界・法制度・ゲームへの反映は別。
'''
(p/'LIVS-international-design-review.txt').write_text(s)
(p/'README.md').write_text(s)
