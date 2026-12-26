import json, pathlib, csv
root=pathlib.Path(__file__).parent
data={
'N21':[
('医療・福祉','米HRSA 地域ヘルスセンター','都市と地方の一次診療、地域でのアクセスと支援','保険・国家給付・病院紹介・本人の所得医療権限はLIVS独自','https://bphc.hrsa.gov/about-health-centers/what-health-center'),
('住宅・建物','米HUD 公営住宅','多様な住宅形式・地域住宅機関の管理・入居条件','民間中心の土地制度との接続、公営の供給、建物寸法・入居権はLIVS独自','https://www.hud.gov/helping-americans/public-housing'),
('農業・食料・地域商店','米USDA 地元食料流通台帳','農産直売・共同購入・卸売と小売の異なる仕組み','食材・農地・収量・生産者・商品ブランドを個別設計','https://www.ams.usda.gov/services/local-regional/food-directories-listings'),
('文化・余暇・建物','Visit the USA 文化芸術都市','創作、市場、公園、地域美術など公共空間とイベント','行事名、作品、施設、建築、生活・言語の地方差を独自化','https://www.visittheusa.com/arts-culture/'),
('司法と安全','USAGov 政府の三権','立法・司法・執行の役割分離と透明性','治安・証拠・審査・救急・相談・被害者支援を独立して設計','https://www.usa.gov/branches-of-government/'),
('新規組織：フェアリッジ交通協同企画','米デンバー都市交通','交通モードの接続と利用者体験の参考','具体的な運行主体・車両・規則・運賃はLIVSの独自設計','https://www.visittheusa.com/destinations/colorado/denver/?no_geo_redirect=true'),
('新規組織：ノースフィールド共同工房','John Deere parts / 米Community College','機器の保守部品と技能訓練の連携','実工房・交換部品・設備・運営組織・資格・法人名は独自','https://www.deere.com/en-us/parts-owner-support/parts/ag-parts-attachments'),
('新規組織：ハートグレイン市民映像室','米文化芸術都市・コミュニティ活動','文化会場や公開展示の地域的役割','新規の自主制作・作品著作権と設備、場所・運営・会員は独自','https://www.visittheusa.com/arts-culture/')
],
'N25':[
('医療・福祉','ペルー保健省 一次医療機関','地域診療・専門病院への接続','医療保険・実施主体と能力、費用・予防・本人状況はLIVS独自','https://www.gob.pe/16727-que-es-el-primer-nivel-de-atencion-de-salud'),
('住宅・建物','ペルー農村住宅PNVR','気候と住環境を照合した改善、地域で施工・管理','高地住宅の材料と断熱・実寸・土地権・工事はLIVS独自','https://www.gob.pe/institucion/pnvr/institucional'),
('農業・食料・地域商店','ペルー サンペドロ市場・アンデス食文化','地元食材と職人、調理方法の異なる生活市場','独自食材と自然条件、レシピ・仕入・販売・鮮度の実状態','https://www.peru.travel/attractions/san-pedro-market'),
('文化・余暇・建物','エクアドル アンデス各都市','地域別市場、工芸、芸術、景観','伝承・住居・服・地方語・創作・行事はLIVS独自化','https://ecuador.travel/en/andes/'),
('自治・司法・安全','ペルー地域自治法・地域権限','中央、地域、自治体の権限分けの比較対象','合議制の法・権利・治安・独立裁判・救急を国別設計','https://www.gob.pe/institucion/jne/normas-legales/8133724-ley-organica-de-gobiernos-regionales-ley-n-27867'),
('新規組織：セルナク路地工房','エクアドルの工芸地域、ペルー技術教育','地域工芸・修理と技能教育の運営比較','実材料、技能、修理工具、交通用品、個別の工房は独自','https://ecuador.travel/en/andes/'),
('新規組織：テリナ地域技能舎','ペルー教育省 技術教育','職業教育と地域産業の接続','学校、技能コース、採用基準、本人の経験は独自','https://minedu.gob.pe/superiortecnologica/catalogo-nacional-oferta-formativa.php'),
('新規組織：谷の交換市運営会','ペルー サンペドロ市場','定期市場の生活用品・食材・出店者・公共交流','独自開催日、商品、住民の関係、出店管理・交易・価格','https://www.peru.travel/attractions/san-pedro-market')
],
'N28':[
('医療・福祉','豪保健省 農村・遠隔地一次医療の評価','距離・人材・設備・地域連携の制約','一次医療、専門、救急、都市・遠隔地を独自に割当て。制度や数値は複製しない','https://www.health.gov.au/sites/default/files/2026-11/evaluation-of-the-coag-s19-2-exemptions-initiative-and-emerging-rural-health-reform_0.pdf'),
('住宅・建物','豪ビクトリア州の社会住宅','公営と非営利の地域住宅、賃貸保証・管理','土地混合型・実戸建/集合住宅・層別供給・居住権は独自','https://www.housing.vic.gov.au/social-housing'),
('飲食・農村・自然','豪アデレード周辺の沿岸・農村生活','気候に応じた栽培、食と市場、地域自然の差','土壌・水・食料供給・独自食文化は原本から詳細化','https://www.australia.com/en/places/adelaide-and-surrounds/guide-to-adelaide.html'),
('水道・電力・地域供給','Water Corporation (西豪州) 供給網','水源の多様化・広域と地域供給・設備の接続','取水、実水量、貯留・設備容量・権限はLIVSで検証','https://www.watercorporation.com.au/our-water/perths-water-supply/integrated-water-supply-scheme'),
('文化・余暇・地域史','Tourism Australia パース/Boorlooの地域文化','都市文化と沿岸自然、地域固有の土地・生活史を尊重','別の世界の地域共同体史を設計し、実世界の先住文化を単純な意匠に転用しない','https://www.australia.com/en/places/perth-and-surrounds/guide-to-perth.html'),
('新規組織：ルーンサイド給水協力会','Water Corporation (西豪州)','地域水源・設備・貯水・管路計画','法人・供給許可・容量・配電との依存はLIVSで生成','https://www.watercorporation.com.au/our-water/perths-water-supply/integrated-water-supply-scheme'),
('新規組織：レッドメア環境調査舎','Water Corporation 水源計画・環境保全','気候・水量・需要の調査と保全判断の考え方','独自研究分野・調査設備・データ・研究職','https://www.watercorporation.com.au/our-water'),
('新規組織：グレイウォルド市民工房','TAFE NSW','技能教育と地域職業の再学習','独自工房、工具、講習、創作作品と利用条件','https://www.tafensw.edu.au/about/')
]}
rows=[]
for cid,entries in data.items():
 for area,model,feature,original,url in entries:
  rows.append(dict(country_id=cid,content_key=area,real_reference=model,study_attribute=feature,livs_original_scope=original,official_source_url=url,status='new_real_reference_proposal_not_adopted'))
(root/'reference-expansion.json').write_text(json.dumps({'status':'reference_proposal_not_adopted','coverage':'supplement to profiles.json; unknown finer physical/model/rights data remains unknown','rows':rows},ensure_ascii=False,indent=2)+'\n')
md=['# WORLD102 西部3代表国 追加リファレンス対応台帳','','profiles.json の現実参照（国・都市・政府・教育・交通・既存ブランド8件）を、医療、住宅、食料、文化、地域制度、公共設備、新規提案した組織まで広げる。既存モチーフとは別の新規参照案。画像、設計図、教材、ブランド素材、実設備、制度数値は使用・複製していない。資料は役割や成立条件を把握するため。実体・正式採用・充分な全件収集は未達。','',
'|国|対象|現実参照|借りる性質|LIVS独自範囲|出典|','|--|--|--|--|--|--|']
for x in rows:md.append(f"|{x['country_id']}|{x['content_key']}|{x['real_reference']}|{x['study_attribute']}|{x['livs_original_scope']}|[公式資料]({x['official_source_url']})|")
md.extend(['','## 今後の細部資料収集','','この段階の対象は機能参照。建物の多視点、実寸、素材、平面図、ブランドロゴ・製品外観の参照、被服・道具・施設、携帯、交通車体、家具、食品、芸術、実行時オブジェクト等は、各設計IDに応じて別途出典/権利/計測/検証を記録する。色や寸法を似せただけでは採用しない。不明な法、施設、技術、生態や地域文化の資料は未知として残す。'])
(root/'reference-expansion.md').write_text('\n'.join(md)+'\n')
print('reference expansion',len(rows),'rows 9 new named org candidates')
