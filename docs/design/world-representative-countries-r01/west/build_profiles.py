#!/usr/bin/env python3
"""Generate WORLD102 three west representatives from WORLD101, with explicit proposal layer."""
import csv, gzip, hashlib, json, pathlib, sys
from collections import Counter
OUT=pathlib.Path(__file__).parent
BASE=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/livs-w101-integration/country-source')
LEDGER=pathlib.Path(sys.argv[2] if len(sys.argv)>2 else '/tmp/livs-w101-country/country-ledger.json.gz')
INPUT_COMMIT='a66101ec4055a737f440addcd0ae17aaad8fd29a'
raw=json.load(gzip.open(LEDGER))
rows={r['country_id']:r for r in raw['rows']}
source=raw['sources']
checks=[]
def check(ok,label):
    checks.append({'pass': bool(ok), 'check':label})
    if not ok: raise ValueError(label)
def read(key):
    f=BASE/source[key]['path']
    b=f.read_bytes()
    h=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
    check(h==source[key]['blob_sha'],key+' fixed source SHA')
    if f.suffix=='.tsv': return list(csv.DictReader(b.decode().splitlines(),delimiter='\t'))
    return json.loads(b)
hubs=read('hubs')
history=read('history')
brands=read('brands')
gov=read('government')
rights=read('landrights')
road=read('road')
sea=read('sea')
proto=read('prototype')

drafts={
'N21':{
'formal_name_candidate':'アーヴェリア連邦 / Federation of Arveria',
'identity':'広域の河川平原と工業都市の自治連邦。州・都市・集落ごとの歴史を同時に保ち、連邦の共通基盤と地元の違いを楽しむ。',
'flag':{'geometry':'2:3、上下深紺帯、中央の白地を一筋の青緑の河川曲線が横断し、その上に三つの琥珀の菱形','meaning':'流域のつながり・地域協約・移動するリヴの多様性。菱形の数は州数ではない。','palette':['#233858','#F4F0DE','#2E828B','#C9974D']},
'geography':'C4中央の大平原・河川と広域都市の候補。西の沿岸拠点との長距離接続、北部内陸の農業や冬の輸送、南側の河川港を異なる生活圏として構想。港・水利・鉄道の実位置や航行可能性は未検証。',
'history':[
('流域の市場網','CV11-E2','複数の市場自治が連絡路と取引記録を共有。単一の祖先国家とはしない。'),
('地域協約と共同議会','CV11-E3','先住地域と多様な移住地域が、土地・交易の紛争を独立した手続きで調整し、段階的に共通制度へ。成立時期と個別合意は未決。'),
('機工と情報産業','CV11-E4','農機・運輸・製造の技能教育から、現代の機工・業務ソフト・デジタル流通圏へ。各社設立年は未決。')],
'culture':[
'アーヴェ語L21を連邦共通候補とし、各地の既存言語・家庭語とL20/L22/L23接触の歴史を別に保存する。言語能力は個人別。',
'地域の河川協約記念日「リバーチャーターデイ」候補を、声明・市・公開討論・音楽・スポーツの任意参加で楽しむ。祝日は地域別に調整。',
'平原の食材と移住由来の献立が交ざる共同食堂、州ごとの創作大会、大学街の自主制作と地域スポーツを生活文化案に。宗教・思想は複数、個人の信仰/無宗教を独立に設計。'],
'governance':'連邦と構成地域の権限を分離した大統領制候補。フェアリッジの議会・行政案とリバーヘイヴンの経済機能を別に扱う。州の固有権限・自治の協定・独立司法・選挙手続きを設計してから個別組織を配置。土地は民間所有中心候補でも通行・取水・保全・地域の権利を土地所有と分ける。',
'city_roles':[
('リバーヘイヴン','Riverhaven','既存名','南部河川・沿岸商業と製造/情報の中心候補','高密商業・集合住宅・輸送の接続'),
('ウェストミア','Westmere','新規名案','西部沿岸の研究・加工・物流の候補','坂や街路の移動、研究所と住宅'),
('フェアリッジ','Fairidge','W80政府所在地名','中央内陸の行政・議会・教育の候補','通勤、行政窓口、公開討論'),
('グレンフォード','Glenford','新規名案','南東内陸の物流・食品加工候補','卸売市場、日々の交通'),
('ノースフィールド','Northfield','新規名案','北部内陸の農業支援・工房の候補','郊外住宅と修理業'),
('ウィンドショア','Windshore','新規名案','北西沿岸の地場商業・輸送候補','沿岸の集落と徒歩生活'),
('ハートグレイン','Heartgrain','新規名案','北中部の大都市圏候補','大規模住宅、教育、公共交通と多職種'),
('イーストワード','Eastward','新規名案','東側内陸の広域交流・小都市候補','他国を経由する移動の権限と代替')],
'rural':'R-N21は一つの集約域であり実際の農村一個ではない。市場集落、農業機械の修理工房、通学/通勤拠点、自然保全域の配置を地形と道路に照合。',
'new_orgs':[
('フェアリッジ交通協同企画','地域公共交通の予約・運行候補','N21-U03'),
('ノースフィールド共同工房','農機の修理・技能訓練候補','N21-U05'),
('ハートグレイン市民映像室','学習・自主制作・公開展示候補','N21-U07')],
'lives':[
('リバーヘイヴンへの転入','20代の一人暮らし・機工見習い候補','賃貸と通勤時間、工具の所有、給与・税と在庫を結ぶ。家族や友人の関係は生成時に決める。'),
('北部の家族経営','複数世代の農業世帯候補','育成・天候・農機故障・修理代・収穫時期、家族の役割や教育の選択を追う。'),
('首都候補の地域参加','働きながら議会・市民活動に関心のある成人候補','情報と実際の制度を区別。請願・公開会議・投票は権限と時間を要し、自律・手動いずれも可能。')],
'cross_border':'N21-U07→N21-U08の道路候補ROAD-0153は同国の拠点同士だがN23経由（4回の境界遷移）。道路の国境を跨ぐ権限を必ず確認。N21-U01→N22-U02のSEA-0045は港・航行条件・入国権限の未確定な海上候補。',
'fixture':{'title':'同国内目的地への越境経路の判定','ref':'ROAD-0153','input':'N21-U07→N21-U08・N23の通過許可なし','expected':'国内両端だから通行可としない。候補路を保留し、権限取得または成立する別経路の照会を行う。通行確定履歴なし。','negative':'同一 country_id のみで無条件承認を拒否。'}},
'N25':{
'formal_name_candidate':'ケルナヤ地域連合 / Union of Kernaya Regions',
'identity':'高地共同体と谷の自治をつなぐ国。異なる標高・気候で暮らしや服装、移動方法、仕事の選択が変わる。観光だけでなく教育、物流、地域産業も自立して成立させる。',
'flag':{'geometry':'2:3、深紫の地に白い二峰の抽象線、中央に緑の谷の開口を置き、下端を銅色帯で結ぶ','meaning':'山地と谷の自治・地域間の接続。山の数は実際の山数を示さない。','palette':['#4D416A','#F3EEE3','#57816A','#B66E4C']},
'geography':'C5西部高山・山間盆地モチーフ。既存の三都市候補はすべて非沿岸・水辺文脈あり。谷の標高、斜度、河川位置、耕地配置は自然班の測定と局所地形の確定を要する。W88非森林耕地候補0km²とW87食料検討面積693.768km²は別ケースなので、実作物供給を認めない。',
'history':[
('谷と水辺の交流','CV13-E2','周辺河川流域との交換や独立した高地市場の成立を検討。CV13は地理文脈であり、高地共同体の祖先や同一国家を意味しない。'),
('峠を越える地域協約','CV14-E3','谷ごとの代表と交易路管理の協約を段階的に制度化する候補。CV14は地域間文脈のみ、時期・経路は未決。'),
('地域技能と観光','CV13-E4','調査・加工・教育の周辺発展との接触から、高地の地質調査、輸送、宿泊経営、教育を育てる仮説。現代の国境や法人設立史は未決。')],
'culture':[
'ケルナ語L26を共通候補とし、地域方言やL25/L28の接触言語を本人の生活歴から生成。すべてのリヴが同じ方言・服を使う設定にしない。',
'「谷の交換市」候補では季節の作物・手工芸・修理・食事・地域の音楽を取引と実在の会場から成立させる。時期・名・開催役は未決。',
'石・木・土系の建築は素材分布と耐候・構造制約から選ぶ。信仰・無宗教を個別化し、地域文化を一括りの民族属性にしない。'],
'governance':'合議・評議会制と地方自治の候補。谷/市の代表、共通評議会、独立司法、地域窓口を区別。公有/民間並存の土地制度も、自動的な共同所有とは扱わず各個別権利を登録。取水・通行・保全は別許可。',
'city_roles':[
('アヤルコ','Ayarco','既存名','行政・市場・宿泊/地域体験の中心候補','中心の市場街、医療、学校と住宅'),
('テリナ','Terina','新規名案','北側内陸の交流・地域教育候補','交通・学習・食料販売と住宅'),
('セルナク','Sernak','新規名案','西側内陸の地質調査・製品加工候補','工房・地域輸送・生活サービス')],
'rural':'R-N25は多数の谷、集落、保護域を含む集約域。山間集落の建築・移動は実測した高低差、足場、天候、設備接続に従い、農地・供給は水収支と実収量を確認。',
'new_orgs':[
('セルナク路地工房','修理・地域輸送用品候補','N25-U03'),
('テリナ地域技能舎','地域技術・教育候補','N25-U02'),
('谷の交換市運営会','季節市・出店・地域交流候補','N25-U01')],
'lives':[
('アヤルコで宿の仕事','若年成人の賃貸生活・観光商会見習い候補','宿泊予約、現地体験、清掃や食事の材料、移動の条件をつなぐ。欠員や休暇も実際の予定。'),
('谷の農業世帯','複数世代・地域栽培を検討する世帯候補','水利用、土壌、種、季節、作物の出荷を検証。収量が未判明なら購入・別仕事も選ぶ。'),
('地域の活動を選ぶ生活','工具に詳しい成人が地域工房や学習を兼ねる候補','地形や疲労で外出時間が変わり、技能を教えたり学んだりし、地域の意思決定へ参加。')],
'cross_border':'N25-U01→N25-U03のROAD-0171はN26通過で境界遷移2。同国内かつ通過第三国なしのROAD-0173はN25-U02→N25-U03だが、U01からU02への接続が成立したとは扱わない。海路候補なし。',
'fixture':{'title':'谷圏の仕事先へ移動できるか','ref':'ROAD-0171','input':'N25-U01→N25-U03・N26の通過許可なし、ROAD-0173はU02→U03のみ','expected':'直接候補は通行未成立。別経路が全区間接続・権限・実高低差を満たすまで、予定調整/宿泊/代替交通の照会。','negative':'ROAD-0173をU01からの自動迂回として扱わない。'}},
'N28':{
'formal_name_candidate':'オルメイラ連邦王国 / Federated Realm of Ormeira',
'identity':'広い乾燥内陸と温帯沿岸をつなぐ連邦。地域によって水、電力、自然管理と都市生活が大きく異なり、共通の資源収支から多様な暮らしを成立させる。',
'flag':{'geometry':'2:3、夜青と黄土に上下を分け、中央に白い水平線の弧、左上に明るい緑の小円','meaning':'沿岸と内陸・相互の生活環境・水と保全。自治地域数や星座の実配置は表さない。','palette':['#273C53','#C59053','#ECE8D7','#89A886']},
'geography':'C6南部の温帯沿岸と乾燥内陸モチーフ。西〜南〜東側の沿岸6拠点候補と非沿岸政府所在地候補を持つ。U07は雨依存文脈なし、水源と給水網を別確認。地下資源の実採掘量、所有、水源、発電ポテンシャル未確定。',
'history':[
('季節河川の自治拠点','CV15-E2','水の季節変化への地域ごとの取決めと交換拠点候補を基礎にする。単一国家・単一文化への直結は避ける。'),
('内陸・沿岸の地域協約','CV15-E3','交通や保全・水利の共通協約を地域側から積み上げ、自治と中央の役割を整理。世襲の象徴元首が成立する詳史は未決。'),
('地域電力と産業','CV15-E4','交通、電力、農業や環境研究、都市産業の技能と組織を発展させる仮説。具体的な企業設立年は未決。')],
'culture':[
'オルメ語L29を共通候補にし、地元の言語・L24/L30との交流・移住の声を本人の生活歴として残す。先住地域の権利と個別史を文化だけで代用しない。',
'「季節水路の日」を仮称として、地域の水利史の展示、自然観察、集会、工房体験を行う候補。地域別の開催・参加は自由。',
'沿岸の市場・映像制作・スポーツと内陸の研究・野外活動・地域公演を共存させる。信仰や思想は世帯ごとに異なり得る。'],
'governance':'連邦制下の立憲君主・議会制候補。グレイウォルドの政府所在地とメロウベイの経済拠点は別。内閣・議会・地域の権限、象徴元首の制限、税と地域の財源を分離。土地混合型の所有・公共/民間/共同保全、取水権限などを独立管理。',
'city_roles':[
('メロウベイ','Mellow Bay','既存名','南部沿岸の電力設備・商業中心候補','沿岸住宅・商店・設備技術職'),
('サンドウェイ','Sandway','新規名案','西部沿岸の物資加工・地域調達候補','輸送、仕事、生活サービス'),
('レッドメア','Redmere','新規名案','北東側沿岸の水/環境研究候補','研究所と居住・交通'),
('シルヴァコースト','Sylvacoast','新規名案','南端沿岸の地域文化・サービス候補','自然散策、地場商店、余暇'),
('オークフロント','Oakfront','新規名案','南西沿岸の物流と食品加工候補','市場・整備・集合住宅'),
('グレイウォルド','Greywold','W80政府所在地名','内陸の行政・公教育候補','議会、行政、通勤、地域サービス'),
('ルーンサイド','Roonside','新規名案','東側沿岸の供給・地域産業候補','給水・設備と住環境の検証')],
'rural':'R-N28は集合体で、乾燥内陸・農村・資源調査・保全域を地域の水収支、権利、移動距離、実際の自然条件から区別。単一鉱区や一律都市不足の数値にしない。',
'new_orgs':[
('ルーンサイド給水協力会','地域給水・設備の計画候補','N28-U07'),
('レッドメア環境調査舎','環境調査・技能教育候補','N28-U03'),
('グレイウォルド市民工房','地域設備の修理・創作候補','N28-U06')],
'lives':[
('メロウベイの電設見習い','成人の賃貸・設備技術職候補','日々の給与、部品、設備容量、実際の工具、停電への対応と休息をつなぐ。'),
('乾燥内陸の地域生活','地域農業・調査に関わる世帯候補','水と電力の供給、栽培条件、交通費の季節差を追い、生活手段を柔軟に選ぶ。'),
('首都候補の公的仕事','行政職志望・学習者候補','地域の権限と手続き、議会・行政、必要な教育を実際の予定と資格に接続する。')],
'cross_border':'N28-U01→N30-U02 SEA-0059とN28-U01→P016-U01 SEA-0060は海路候補。両者の港・水深・運航・関税・取引権限は未成立。N28-U01→N28-U04 ROAD-0205は国内のみだが実在道路ではない。',
'fixture':{'title':'停電時の生活と越境部品調達','ref':'SEA-0059','input':'メロウベイで設備復旧用部品が不足、N30方面海路に港や取引の承認なし','expected':'部品は自動出現せず、供給契約・在庫・輸送・許可・到着を順に照会。承認未成立なら設備の実容量・代替供給・予定を再評価。','negative':'海路候補だけで在庫、発電容量、輸入権を増やさない。'}}
}
# Research inspiration only: official web references, not earlier adopted W69 specifics.
def ref(model,focus,own,url):
    return {'real_reference':model,'study_attribute':focus,'livs_original_scope':own,'official_source_url':url,'status':'new_W102_reference_proposal_not_adopted'}
references={
'N21':{
'country_regions':[
ref('米国・北米中央部','連邦、州、行政中心と各都市圏の経済機能、河川都市/西部沿岸/平原の多様さ','架空の8拠点、独自共同体史、国境・州境・言語・経済をLIVS地形から生成','https://www.usa.gov/branches-of-government/'),
ref('米国 デンバー・シアトル・ヒューストン','山地と都市交通、沿岸文化と市場、南部沿岸と河川・大都市の組合せ','景観・街路・地形・建物はLIVSオリジナル。地理の1対1対応ではない','https://www.visittheusa.com/destinations/colorado/denver/?no_geo_redirect=true')],
'cities':[
ref('ヒューストン、シカゴ','N21-U01リバーヘイヴンの河川/沿岸都市、商業・文化・市街地','港湾／水辺と商業を接続。固有のランドマーク・都市構造・人口を複製しない','https://www.visittheusa.com/arts-culture/'),
ref('シアトル','N21-U02ウェストミア、U06ウィンドショアの沿岸生活・市場・水上交通の参考','個別の地形、交通アクセス、運行、地域差はLIVS設計','https://www.visittheusa.com/destinations/washington/seattle/'),
ref('ワシントンD.C.','N21-U03フェアリッジの議会・行政・公園・美術館と日常都市','首都機能だけ参照。議事堂・記念碑・プラン等は独自','https://www.visittheusa.com/destinations/washington-dc/'),
ref('デンバー、シカゴ','N21-U04/05/07/08の内陸都市、交通・食品市場・産業・文化の対比','位置・自然・都市規模は元データ。地理・機能は個別検証','https://www.visittheusa.com/arts-culture/')],
'services':[
ref('USAGov','連邦三権、窓口・情報の分離','憲章・権限・選挙・税率・公的福祉を国別に独自規定','https://www.usa.gov/branches-of-government/'),
ref('米教育省 Community College','職業訓練と高等教育の接続','地域工房・教育・給与と資格を独自制度で連動','https://www.ed.gov/higher-education/find-college-or-educational-program/community-college'),
ref('米国都市の公共交通（デンバー）','徒歩・自転車・ライトレール・バスの接続','住区、交通車両、時刻・運賃は独自。実路線条件未決','https://www.visittheusa.com/destinations/colorado/denver/?no_geo_redirect=true')],
'brands':[
('G02',ref('Microsoft Surface / Microsoft Store for Business','業務用端末とソフト・AI補助、調達・サポート','Nexvell Desk独自製品外観、OS/ソフト、価格・契約・ブランド史','https://www.microsoft.com/en-us/surface/business')),
('G05',ref('Ford','実用車の複数車型・動力方式と家庭利用','Aureliq Harrow独自の造形、機構、重量・燃費・安全と整備設定','https://www.ford.com/new-hybrids-evs/')),
('G26',ref('Walmart','食料・用品の総合小売、店舗とオンライン販売','Oakridge独自の店舗・供給網・品揃え・価格・物流','https://corporate.walmart.com/about')),
('G30',ref('NIKE','競技者向け用品・スポーツ活動の支援','BERICの用品規格、競技との互換・企画・模様やロゴを独自に','https://about.nike.com/en/topics/brand-of-athletes')),
('D-N21',ref('John Deere','機械・交換部品・保守の役割と整備用品','Riverhaven Worksの工具・部品設計、工房、互換性・修理契約','https://www.deere.com/en-us/parts-owner-support/parts/ag-parts-attachments'))]},
'N25':{
'country_regions':[
ref('ペルー、エクアドルのアンデス','高地の盆地・山岳多様性・市街文化・地域市場','実地形に従う独自の谷、街区、建築・衣料・生活史。単一民族モデルにしない','https://ecuador.travel/en/andes/'),
ref('ペルー クスコ・アレキパと周辺','高地と歴史市街、地形に適応した地域経済・観光','架空国の制度・山名・地形・個別の文化伝承は独自','https://www.peru.travel/destinations/cusco')],
'cities':[
ref('クスコ、アレキパ','N25-U01アヤルコの丘陵・旧市街商業・行政と旅程拠点の比較','市場と生活の配置を元の地理に照合。特定の寺院、広場、建物を複製しない','https://www.peru.travel/destinations/arequipa'),
ref('キト、オタバロ','N25-U02テリナ、北側の地域交流／市場と教育','市・学校、生活路線、職業・言語の構成は独自','https://ecuador.travel/en/andes/'),
ref('アレキパ、リオバンバ','N25-U03セルナク、山間都市の景観・地質・物流','実地形と標高、街路、鉱物と建材照合。固有山・大聖堂・遺跡はコピーしない','https://ecuador.travel/en/andes/')],
'services':[
ref('ペルーの地域自治','地域と中央の権限、分権と参加の比較研究（ケルナヤ合議の同一制度ではない）','国の合議制・地方権限・司法・所有許可はLIVS固有','https://www.gob.pe/institucion/jne/normas-legales/8133724-ley-organica-de-gobiernos-regionales-ley-n-27867'),
ref('ペルー教育省技術教育','技術教育の技能と産業の接続、公私の教育供給','技能舎・教育分野・資格・入学権限・容量は独自','https://minedu.gob.pe/superiortecnologica/catalogo-nacional-oferta-formativa.php'),
ref('PeruRail','山岳輸送、観光客と地元利用を分けたサービス、予約条件','自社の地元交通・観光輸送は別容量、経路、運賃と輸送手段。路線、車両、ブランドは独自','https://www.perurail.com/about-us/')],
'brands':[
('D-N25',ref('Casa Andina、PeruRail','宿泊と地域体験、鉄道・観光予約のサービス構造','Ayarco Travel Servicesは宿泊・飲食・旅程手配候補で鉄道事業者とは限らない。固有ロゴ、建物、ツアー・車両を複製しない','https://www.casa-andina.com/en/destinations/arequipa'))]},
'N28':{
'country_regions':[
ref('オーストラリア','乾燥内陸と沿岸生活圏・連邦と地域の差','LIVSの独立大陸C6上の国域、歴史、自然・資源・州/地方区分を独自設定','https://www.australia.com/en-sg/facts-and-planning/about-australia/cities-states-and-territories.html'),
ref('オーストラリア南西部・南部沿岸','沿岸都市の住宅・商業、自然保全、長距離移動の比較','実際の地域権利・先住社会の歴史を単純置換せず、新しい架空の生活史にする','https://www.australia.com/en/places/perth-and-surrounds/guide-to-perth.html')],
'cities':[
ref('メルボルン、シドニー','N28-U01メロウベイの沿岸都市と商業・文化の比較','座標を変更しない。固有ランドマーク、港湾構造等は独自','https://www.australia.com/en/places.html'),
ref('パース','N28-U02サンドウェイ・U05オークフロントの西部/南西部の沿岸都市と交通・住宅比較','公園や地域産業・港の設計は自然、水供給、人口と権利に接続','https://www.australia.com/en/places/perth-and-surrounds/guide-to-perth.html'),
ref('ブリスベン、アデレード、ホバート','N28-U03/04/07の沿岸研究・文化・給水地域の差を検討','気候に応じた家屋・水源・輸送・地域産業は元データから。都市の1対1写しではない','https://www.australia.com/en/places.html'),
ref('キャンベラ','N28-U06グレイウォルドの行政都市・議会・文化と生活の融合','政府所在地候補の役割の参考のみ、街路・議事堂・歴史はLIVS独自','https://www.australia.com/en-us/places/australian-capital-territory.html')],
'services':[
ref('Australian Parliamentary Education Office','憲法上の君主制・連邦と議会の制度','元首の歴史・自治協約・地域法・税・福祉を独自設定','https://peo.gov.au/understand-our-parliament/how-parliament-works/system-of-government/introducing-system-of-government'),
ref('TAFE NSW','産業連携の職業教育とキャリア変更','技能過程の内容・資格、地域の入学と枠を独自に','https://www.tafensw.edu.au/about/'),
ref('オーストラリアの長距離航空・道路・鉄道','大きな地域間距離に対する交通選択・供給','距離は半径1250kmのLIVSで計算、運行経路は実条件で検証','https://www.australia.com/en/facts-and-planning/getting-around/how-to-get-to-australias-most-iconic-cities-and-destinations.html')],
'brands':[
('G20',ref('AGL Energy / Aggreko AU','豪州で見られる発電・蓄電・地域供給・企業設備サービス','Ormeira Flux独自の電源・設備部品・供給契約・耐久・容量。実設備や製品意匠を複製しない','https://www.agl.com.au/about-agl/our-company')),
('D-N28',ref('Aggreko AU','地域設備・電力機器の供給保守サービス比較（多国籍企業）','Mellow Bay Energy Worksの技術職、設備・修理・料金・ブランド史を独自化','https://www.aggreko.com/en-au/solutions'))]}
}
profiles=[]
for cid,d in drafts.items():
    r=rows[cid]
    g=next(g for g in gov if g['country_id']==cid)
    p=next(p for p in proto if p['id']==cid)
    lr=next(x for x in rights if x['country_id']==cid)
    h=[x for x in hubs if x['country_id']==cid]
    b=[x for x in brands if x['country_id']==cid]
    hids=[x['hub_id'] for x in h]; check(hids==r['people']['urban_hub_ids'],cid+' hubs exact')
    check(len(h)==len(d['city_roles']),cid+' city coverage')
    check(sum(int(x['catchment_urban_total']) for x in h)==r['people']['urban_candidate'],cid+' urban total')
    check(r['people']['urban_candidate']+r['people']['rural_candidate']==r['people']['population_candidate'],cid+' population')
    check(sum(r['people']['age_cohorts_candidate'].values())==r['people']['population_candidate'],cid+' age total')
    check(set(x['id'] for x in b)==set(r['economy']['organization_ids']),cid+' existing organizations')
    check(set(x['brand_id'] for x in b)==set(r['economy']['brand_ids']),cid+' existing brands')
    check(g['government_seat_id']==r['institutions']['government_seat_candidate'],cid+' government seat')
    check(g['primary_economic_hub']==r['institutions']['primary_economic_hub_candidate'],cid+' economic seat')
    check(lr['profile_id']==r['institutions']['land_rights_candidate'],cid+' land rights')
    check(r['history_culture']['prototype']['history_context_ids']==p['history_context'].split(','),cid+' CV context')
    check(r['history_culture']['prototype']['relation']==p['relation'],cid+' CV relation')
    check(set(x[0] for x in references[cid]['brands'])==set(r['economy']['organization_ids']),cid+' brand reference coverage')
    checks_by_ref=set(x[0] for x in references[cid]['brands'])
    check(all(x.startswith(('G','D-')) for x in checks_by_ref),cid+' candidate brand identifiers')
    histories=[]
    for label,eid,description in d['history']:
        event=next(x for x in history['events'] if x['event_id']==eid)
        check(event['region_id'] in r['history_culture']['prototype']['history_context_ids'],cid+' CV '+eid)
        histories.append({'label':label,'proposal':description,'source_event':event,'date_of_proposed_event':None,'formal_adoption':False})
    cities=[]
    for i,x in enumerate(h):
        nm,en,kind,role,feature=d['city_roles'][i]
        if x['name_ja']: check(nm==x['name_ja'],x['hub_id']+' W73 name')
        if x['hub_id']==g['government_seat_id']: check(nm==g['government_seat_ja'],x['hub_id']+' W80 seat name')
        cities.append({'hub_id':x['hub_id'],'zone_id':'U-'+x['hub_id'],'name_candidate_ja':nm,'name_candidate_en':en,'name_status':kind,
                       'formal_adoption':False,'proposal_role':role,'proposal_district':feature,'W73_record':x,
                       'government_seat_candidate':x['hub_id']==g['government_seat_id'],
                       'economic_hub_candidate':x['hub_id']==g['primary_economic_hub']})
    check(len(set(x['name_candidate_ja'] for x in cities))==len(cities),cid+' local city names unique')
    check(all(x[2] in hids for x in d['new_orgs']),cid+' new organizations anchor')
    event_refs=[x for x in history['events'] if x['region_id'] in r['history_culture']['prototype']['history_context_ids']]
    froute=next(x for x in road+sea if x['id']==d['fixture']['ref'])
    check(froute['from_country']==cid or froute['to_country']==cid,cid+' route country endpoint')
    check(froute['country_entry_permission_required'] is True,cid+' cross-border permission flag')
    check(froute['actual_route_verified'] is False,cid+' route only candidate')
    check(r['service_envelopes']['health']['W79_clinic_combined']-r['service_envelopes']['health']['W95_clinic_components']==r['service_envelopes']['health']['clinic_rounding_delta_W79_minus_W95'],cid+' distinct health aggregates')
    for block in ['country_regions','cities','services']:
        check(len(references[cid][block])>=2,cid+' references '+block)
    profile={'country_id':cid,'continent_id':r['geography']['continental_survey']['region'],
        'status':'proposal_not_adopted','source_commit':INPUT_COMMIT,'source_record_key':f'rows[country_id={cid}]',
        'source_ledger_sha256':hashlib.sha256(LEDGER.read_bytes()).hexdigest(),
        'existing_W101_record':r,'existing_W69_prototype':p,'existing_W80_governance_record':g,
        'identity':{'formal_name_proposal':d['formal_name_candidate'],'national_identity_proposal':d['identity'],'flag_text_concept':d['flag'],'adopted':False},
        'geography':{'interpretation_proposal':d['geography'],'physical_detail_unknown':True},
        'history':{'source_context_events':event_refs,'proposed_local_events':histories,'national_chronology_adopted':False,'calendar_epoch' : None},
        'culture':{'proposals':d['culture'],'actual_population_distribution':None},
        'institutions':{'proposal':d['governance'],'actual_legal_adoption':False},
        'economy_brands':{'existing_brand_records':b,'new_organization_proposals':[{'name':n,'purpose':purpose,'hub_id':hub,'actual_organization_id':None,'adopted':False} for n,purpose,hub in d['new_orgs']],
        'currency_real_fx':None,'actual_market_availability':None},
        'settlements':{'cities':cities,'rural_proposal':d['rural'],'actual_building_and_housing_ids':None},
        'networks_services':{'source_envelopes':r['service_envelopes'],'transport_candidates':r['transport'],
        'proposal':'都市・地方で医療、教育、交通、生活用品、電力、水、通信、廃棄、救急を接続。容量・権限・設置場所と稼働時間を各需要に照合。','actual_services_and_capacity_verified':False},
        'daily_life':{'scenarios':[{'label':a,'scenario_type':b,'proposal':c,'runtime_person_id':None,'has_started':False} for a,b,c in d['lives']]},
        'cross_border':{'proposal':d['cross_border'],'fixture':{**d['fixture'],'route_evidence':froute,'test_kind':'design_acceptance_definition_not_executed','status':'not_run'},'ratified_agreements':[]},
        'real_reference_coverage':{**references[cid],'brands':[{'source_org_id':i,**ref} for i,ref in references[cid]['brands']]},
        'unknowns':['詳細地形・気候・水利・実資源と環境リスク','個別の国・地域・都市名/国号/旗/紋章の採用','国家成立年・具体的な宗教・言語人口分布・地方史','実際の憲法・法人・税率・通行権・自治区域・国籍移住権','実為替・価格・製造供給・実雇用・企業設立年','実リヴ/世帯/建物/学校/病院/道路/港湾/設備・容量・住区境界','実ゲーム試験・保存・マルチ・描画/性能・正式導入'],
        'gate':{'design_proposal_generated':True,'actual_runtime_generation':False,'formal_adoption':False,'actual_gameplay_tested':False}
    }
    profiles.append(profile)
# Render a readable deliverable, including explicit references for every existing brand and representative region.
def n(v): return f'{v:,}'
md=['# WORLD102 西部3代表国｜国別詳細設計候補','',
'W101固定点 '+INPUT_COMMIT+' の国別台帳を読み取り、既存候補の数値・ID・出典を維持した上で現在の設計案を追記した。全項目は比較用。実際の国名・首都・法・国旗・組織の正式採用、実体生成、ゲーム実装を行っていない。新しい参考国/都市/ブランドはW102で調査した比較素材で、W69で採用済みの具体的なモデルではない。実在名称やロゴ、衣装・製品意匠・街区・歴史・作品を複製しない。', '',
'## 共通比較','',
'|ID・国|大陸|面積km²|人口候補|都市人口候補|農村人口候補|世帯候補|都市拠点数|政治制度/通貨|','|--|--|--:|--:|--:|--:|--:|--:|--|']
for p in profiles:
    r=p['existing_W101_record']; ppl=r['people'];i=r['institutions']
    md.append(f"|{p['country_id']} {r['name']['display_ja']}|{p['continent_id']}|{n(r['geography']['land_km2'])}|{n(ppl['population_candidate'])}|{n(ppl['urban_candidate'])}|{n(ppl['rural_candidate'])}|{n(ppl['household_count_candidate'])}|{len(ppl['urban_hub_ids'])}|{p['existing_W80_governance_record']['constitutional_form_ja']}・{p['existing_W80_governance_record']['territorial_form_ja']} / {i['currency_candidate']['code']}|")
for p in profiles:
    cid=p['country_id'];d=drafts[cid];r=p['existing_W101_record'];people=r['people'];gov=p['existing_W80_governance_record']; inst=r['institutions'];eco=r['economy'];s=r['service_envelopes']
    md += ['',f"## {cid} {r['name']['display_ja']}（{r['name']['display_en']}）", '',
        '### 1. 国家の輪郭 / 国旗案（新規候補）','',
        f"- 国号候補：{d['formal_name_candidate']}。{d['identity']}",
        f"- W69の参照：{p['existing_W69_prototype']['motif']}。候補名の正式採用は未決。",
        f"- 国旗：{d['flag']['geometry']}。{d['flag']['meaning']} 色候補：{', '.join(d['flag']['palette'])}。実図版・紋章・既存旗との意匠照合と承認は未実施。",
        '','### 2. 地理・自然と地域の違い','',d['geography'],
        f"- 面積候補 {n(r['geography']['land_km2'])} km²。W88都市土地候補 {n(eco['landuse_candidate_km2']['urban_footprint'])}km²、農村 {n(eco['landuse_candidate_km2']['rural_footprint'])}km²、保護予約 {n(eco['landuse_candidate_km2']['protection_reservation'])}km²。未配分域は未利用の証明ではない。",
        '', '### 3. 歴史に接続する候補','',
        f"既存文脈 {', '.join(r['history_culture']['prototype']['history_context_ids'])}（{r['history_culture']['prototype']['relation']}）。地理上の関連は祖先関係の確定ではない。以下の時点はW67文脈イベントの候補で、国の正式成立年ではない。"]
    for a in p['history']['proposed_local_events']:
        e=a['source_event'];md.append(f"- {a['label']}：{a['proposal']}（{e['event_id']}、相対世界年{e['time_relative_world_year']}、新規出来事の日付・確定年号は未決）")
    md+=['','### 4. 言語・文化と生活習慣','']
    md += ['- '+x for x in d['culture']]
    md += ['', '### 5. 国・地域の制度','',d['governance'],
           f"- W80 {gov['constitutional_form_ja']}（{inst['constitutional_form_candidate']}）＋{gov['territorial_form_ja']}（{inst['territorial_form_candidate']}）。政府所在地候補 {gov['government_seat_ja']}（{gov['government_seat_id']}）；経済中心候補 {inst['primary_city_display_ja']}（{inst['primary_economic_hub_candidate']}）。",
           f"- W81医療/教育/年金/雇用 {inst['service_policy_candidate']}、W82財政 {inst['fiscal_candidate']}、W83治安司法 {inst['justice_candidate']}。未採用コードであり国別法、税率、制度の各条件、犯罪組織対応は証拠に基づく処理を後続設計。",
           '', '### 6. 経済・商業・ブランド','',
           f"- 通貨 {inst['currency_candidate']['name']}（{inst['currency_candidate']['code']}）、W77比較賃金指数 {eco['wage_80h_index']}、物価指数 {eco['common_basket_price_index']}。実為替・取引価格未確認。",
           f"- {eco['industry_direction']}。雇用候補枠 {n(eco['jobs']['planned_slots_candidate'])}、比較マッチ上限 {n(eco['jobs']['group_match_ceiling'])}。実雇用人数ではない。",
           '|既存ID|組織・ブランド候補|製品/サービス候補|成立条件|','|--|--|--|--|']
    for b in p['economy_brands']['existing_brand_records']:
        md.append(f"|{b['id']} / {b['brand_id']}|{b['org_ja']} / {b['brand_ja']}|{b['product_example']}|{b['required']}|")
    md+=['','新規地域団体・企業候補（名称案、未発番、未設立）：']
    md += [f"- {name}（{hub}）：{purpose}" for name,purpose,hub in d['new_orgs']]
    md+=['','### 7. 都市と地方（すべて既存拠点に接続）','',
    '|拠点|候補名|元座標(経度,緯度)|都市圏人口候補|地域機能の提案|','|--|--|--|--:|--|']
    for x in p['settlements']['cities']:
        w=x['W73_record'];md.append(f"|{x['hub_id']}|{x['name_candidate_ja']}（{x['name_status']}）|{w['longitude']}, {w['latitude']}|{n(int(w['catchment_urban_total']))}|{x['proposal_role']}。{x['proposal_district']}|")
    md += ['',d['rural'],
           '', '### 8. 暮らしの供給・交通','',
        f"- W93住宅候補 {n(s['housing']['stock_units_candidate'])}、利用可能候補 {n(s['housing']['usable_units_candidate'])}、モデルマッチ上限 {n(s['housing']['matched_ceiling'])}。実建物や入居状況ではない。",
        f"- W86 14日水需要 {n(s['utility']['water_L_14d'])}L、電力 {n(s['utility']['electricity_Wh_14d'])}Wh、同時接続候補 {n(s['utility']['possible_simultaneous_connections'])}。必要供給と実設備は区別。",
        f"- 教育コース枠候補 {n(s['education']['course_seats_candidate'])}、モデル提供上限 {n(s['education']['course_service_ceiling'])}。診療W79 {n(s['health']['W79_clinic_combined'])}、W95合算 {n(s['health']['W95_clinic_components'])}（整数配分差 {s['health']['clinic_rounding_delta_W79_minus_W95']}）。混ぜない。救急とデジタル・文化は既存W95/W86/W96の重複集計を避ける。",
        f"- W79需要候補14日：{', '.join(k+'='+n(v) for k,v in eco['demand_14d'].items())}。異なる単位、実消費ではない。",
        f"- 交通候補（両端のいずれかが国域）：{', '.join(k+'='+str(len(v['endpoint_refs'])) for k,v in r['transport']['modes'].items())}。実態/権限/容量は未確定。",
        '', '### 9. 生活開始候補（実リヴ未生成）','']
    md += [f"- **{a}**：{b}。{c}" for a,b,c in d['lives']]
    md += ['', '### 10. 国際関係・設計検査','', d['cross_border'],f"- 地域機関への候補：{inst['regional_interest_candidate']}。批准・取引・通行権は未確定。",
        f"- 検査案 **{d['fixture']['title']}**：{d['fixture']['input']} → {d['fixture']['expected']} 不合格：{d['fixture']['negative']}。条件設計のみ、実ゲームで未検証。",
        '', '### 11. 現実参照の対応（W102新規提案）','',
        '|分類・対象|現実参照|借りる性質|LIVS独自範囲|出典|','|--|--|--|--|--|']
    for cat in ['country_regions','cities','services','brands']:
        for x in p['real_reference_coverage'][cat]:
            md.append(f"|{cat} {x.get('source_org_id','')}|{x['real_reference']}|{x['study_attribute']}|{x['livs_original_scope']}|[公式資料]({x['official_source_url']})|")
    md += ['', '### 12. 未決・次の検査','']+['- '+x for x in p['unknowns']]
md += ['', '## 保存・照合方法','',
       '既存台帳をコピーした部分、W69/W73/W80等の実ファイルの候補値、W102新規提案を区別。build_profiles.pyで原本参照SHA、人口集約、拠点名、ブランドID、歴史文脈、国境権限、W79/95差分を検査。出力の validation.json には設計照合だけを記録し、実機は0件。']
(OUT/'README.md').write_text('\n'.join(md)+'\n')
(OUT/'profiles.json').write_text(json.dumps({'status':'design_candidate_only','fixed_commit':INPUT_COMMIT,'profiles':profiles},ensure_ascii=False,indent=2)+'\n')
(OUT/'validation.json').write_text(json.dumps({'status':'design_source_validation_only','checks':len(checks),'passed':sum(x['pass'] for x in checks),'failed':sum(not x['pass'] for x in checks),'runtime_tests':0,'rows':checks},ensure_ascii=False,indent=2)+'\n')
print('profiles',len(profiles),'checks',len(checks),'pass',sum(x['pass'] for x in checks))
