# W104 independent proposal values; all sizes metres, not surveyed streets nor construction code.
# 8-12 candidate conditions derived from W103 reference directions, not exact layouts.
# section rows from left frontage to right frontage.
DESIGNS=[
 dict(id="S01",title="小さな駅前・商住街",models="日本 → ミナシロ",use="駅に向かう日常の通学・買物、2–5階程度の混在",length=64,rows=[("歩道",2.5,"walk"),("緑・荷捌き",1.5,"green"),("道路",6,"traffic"),("歩道",2.5,"walk")],
 sides=[(12,[12,10,15,17],[10.5,7,14,17.5],["shop","home","clinic","shop"]),(11,[16,12,12,14],[14,10.5,10.5,7],["shop","home","office","shop"])],grade=1.2,roof="mixed",reference="N08-U01（千凪）を起点とする駅前候補。横浜のみなとみらい・国交省自転車指針、JR東京駅の機能参考。駅・軌道は街路外で位置未決。"),
 dict(id="S02",title="高密度・交通軸の商住街",models="中国 → シュンレイ",use="広い主軸・生活サービスの低層基壇と上階住居",length=96,rows=[("歩道",4.5,"walk"),("自転車",2.5,"cycle"),("緑",2,"green"),("道路",7,"traffic"),("中央バス等",6.5,"transit"),("道路",7,"traffic"),("緑",2,"green"),("自転車",2.5,"cycle"),("歩道",4.5,"walk")],
 sides=[(19,[18,24,22,20],[31,24,38,31],["shop","office","shop","clinic"]),(16,[20,22,24,18],[24,31,24,38],["office","shop","home","shop"])],grade=0.8,roof="flat",reference="N06-U01（リンファン）の近代商住と公共空間候補。上海の水辺資料は広域参照、ここに川や港を強制しない。軌道・バス運行の成立別。"),
 dict(id="S03",title="中密度・中庭市街の大通り",models="ドイツ → エルヴァン／フランス → ルミエル",use="工房・住宅・街路樹、各建物の背後を中庭に開く",length=80,rows=[("歩道",3.5,"walk"),("自転車",2,"cycle"),("緑",1.5,"green"),("道路",6.5,"traffic"),("公共交通",6,"transit"),("緑",1.5,"green"),("自転車",2,"cycle"),("歩道",3.5,"walk")],
 sides=[(14,[18,16,14,18],[17.5,14,21,17.5],["shop","work","home","clinic"]),(15,[16,18,18,14],[17.5,21,14,17.5],["shop","home","office","shop"])],grade=0.6,roof="mixed",reference="ベルクレア／ヴァルドールの商住・工房・公共サービス候補。ベルリン・バーゼル・パリの都市構成の参考。ここでは4–6階程度。"),
 dict(id="S04",title="低層テラス・ハイストリート",models="アイルランド → ブレイノル／イギリス → アルブレイン",use="長屋住居・小店・バス、奥に裏庭と荷受口",length=72,rows=[("歩道",2.5,"walk"),("停留・荷受",2.5,"service"),("道路",6.5,"traffic"),("歩道",2.5,"walk")],
 sides=[(11,[12,8,10,8,12,12],[10.5,7,10.5,7,10.5,10.5],["shop","home","shop","home","work","home"]),(12,[10,10,12,8,8,14],[10.5,10.5,7,7,10.5,10.5],["home","shop","home","home","shop","office"])],grade=1.0,roof="pitched",reference="ヘイズフォード／ウィンドミアの住宅・地域店の候補。ダブリン／コークと英国ハイストリート資料の役割参考。内街区として港や運河を描かない。"),
 dict(id="S05",title="寒冷・傾斜地の生活通り",models="ノルウェー → スキェルナ／スイス → ヘルナス",use="小さな木・石の住区、暖房・雪置きと歩行補助",length=72,rows=[("歩道",2.5,"walk"),("雪・緑",2,"green"),("道路",6,"traffic"),("雪・緑",2,"green"),("歩道",2.5,"walk")],
 sides=[(10,[14,14,12,18],[7,10.5,7,14],["home","clinic","work","shop"]),(10,[16,12,14,16],[10.5,7,10.5,7],["home","shop","home","office"])],grade=4.0,roof="pitched",reference="ヴェストヴィーク／ベルンヴェール候補。ノルウェーのフィヨルド沿岸・木造街区とスイスの地形交通を参考。自然R2診断候補は未採用、雪・谷・海岸の実位置は不明。"),
 dict(id="S06",title="歴史街区・市場広場の通り",models="イタリア → タレシア／スペイン → イベラス／セルビア → ヴェルシア",use="歩行優先、石や漆喰の小区画、荷受時刻・広場",length=72,rows=[("回廊／歩道",3,"walk"),("共用路",5.5,"shared"),("広場・緑",4,"green"),("歩道",2.5,"walk")],
 sides=[(12,[10,12,10,12,12],[10.5,10.5,14,10.5,14],["shop","work","home","shop","home"]),(13,[14,10,18,14],[14,10.5,14,10.5],["shop","home","shop","clinic"])],grade=1.6,roof="mixed",reference="フィオレッタ／アルメラ／カレストラ候補。ボローニャ回廊、バルセロナ歩行計画、ノヴィ・サドの河畔文化参考。セルビア地理原型に海港を創作しない。"),
 dict(id="S07",title="運河・自転車生活軸",models="オランダ → ネーデルヴァ",use="運河と両岸の歩道、自転車、荷受、段差の無い渡橋候補",length=80,rows=[("歩道",2.5,"walk"),("自転車",2,"cycle"),("共用路",3.5,"shared"),("緑・護岸",2,"green"),("水面",10,"water"),("緑・護岸",2,"green"),("共用路",3.5,"shared"),("自転車",2,"cycle"),("歩道",2.5,"walk")],
 sides=[(12,[12,14,12,14,12],[14,10.5,14,10.5,10.5],["home","shop","work","home","office"]),(12,[12,12,14,14,12],[10.5,10.5,14,14,10.5],["shop","home","shop","home","clinic"])],grade=0.2,roof="pitched",reference="デルタダム候補。アムステルダムの水辺公共空間参考。世界側の水位・護岸・橋・船の成立を自然計算で確かめるまで水面は試験用。"),
 dict(id="S08",title="低密度・生活サービスの地域軸",models="アメリカ合衆国 → アーヴェリア／オーストラリア → オルメイラ／ウクライナ → ドレヴァニ",use="住宅、小店、診療・倉庫、農村へつながる地域交通",length=96,rows=[("歩道",2.5,"walk"),("緑",2.5,"green"),("自転車",2,"cycle"),("道路",7,"traffic"),("停留・荷受",2.5,"service"),("緑",2.5,"green"),("歩道",2.5,"walk")],
 sides=[(14,[20,18,20,22],[7,10.5,7,10.5],["home","shop","home","clinic"]),(18,[22,18,22,18],[7,10.5,7,10.5],["work","shop","home","office"])],grade=0.8,roof="mixed",reference="リバーヘイヴン等の低・中密度地区候補。米豪の地域商業・農産物流とドレヴァニの平原生活域。大都市全体の断定に使わない。"),
 dict(id="S09",title="乾燥地・日陰の市場街",models="リビア → アデルム",use="日陰・通風の小市場、日中の熱対策、給水と保守",length=64,rows=[("日陰歩道",3,"walk"),("道路",5.5,"traffic"),("広場・日陰",4,"green"),("歩道",2,"walk")],
 sides=[(12,[10,12,14,14],[7,10.5,7,10.5],["shop","work","clinic","home"]),(11,[12,10,12,16],[7,7,10.5,7],["shop","home","home","shop"])],grade=1.0,roof="flat",reference="マルザーンの候補。リビア・トリポリ広場の都市空間、エジプトの水利資料は副参考。実在の日射/降水/水源を転写しない。"),
 dict(id="S10",title="湿潤地・地域市場と水辺",models="コンゴ民主共和国 → ムヴァリ",use="雨水排水・屋根付荷受・街路緑、地域工房と配送",length=72,rows=[("歩道",2.5,"walk"),("雨水・緑",2.5,"green"),("道路",6,"traffic"),("荷受",2.5,"service"),("雨水・緑",2.5,"green"),("歩道",2.5,"walk")],
 sides=[(13,[12,14,18,12],[7,10.5,7,10.5],["work","shop","home","clinic"]),(12,[14,14,16,12],[10.5,7,7,10.5],["shop","home","work","home"])],grade=1.2,roof="pitched",reference="モンデラ候補。コンゴ盆地の調査・都市文化を参考。河川は別区域で条件成立後に設計。舗装、排水・植生の性能は未検証。"),
 dict(id="S11",title="山間斜面・段状の生活街",models="ペルー → ケルナヤ",use="斜面の段状区画、歩行と小型交通、階差迂回",length=64,rows=[("歩道",2,"walk"),("植栽・排水",1.5,"green"),("道路",5.5,"traffic"),("休憩帯",1.5,"green"),("歩道",2,"walk")],
 sides=[(9,[12,10,14,14],[7,10.5,7,7],["work","home","shop","home"]),(10,[10,14,14,12],[7,10.5,7,10.5],["shop","home","office","clinic"])],grade=5.0,roof="mixed",reference="ケルナヤの高地集落と市街候補。山地の勾配、段差、支持、排水と輸送の検証が前提。具体的な現実遺跡・斜面を複製しない。")
]
# Each country receives two or more archetypes, including an independent rural/lower-density candidate.
MAP={
"N08":["S01","S03","S05","S08"],"N06":["S02","S03","S08"],"N12":["S05","S04","S08"],
"N15":["S09","S08"],"N18":["S10","S08"],"N21":["S08","S03","S02"],"N25":["S11","S08","S06"],"N28":["S08","S04","S09"],
"N10":["S03","S08","S04"],"N11":["S04","S08"],"N13":["S06","S08"],"N14":["S08","S03"],
"P032":["S03","S08","S06"],"P111":["S04","S03","S08"],"P104":["S06","S08","S09"],"P109":["S06","S03","S08"],"P102":["S07","S03","S08"],"P099":["S05","S03","S08"]
}
# Rural village cross-check separate from regional service axis.
DESIGNS.append(dict(id="S12",title="農村・集落の生活小路",models="全18国 → 各地域の農村比較",use="庭・菜園候補・小さな集荷/共同サービスと独立した住居",length=96,rows=[("歩行帯",1.8,"walk"),("草・排水",1.5,"green"),("共用路",4.5,"shared"),("草・排水",1.5,"green"),("歩行帯",1.8,"walk")],
 sides=[(12,[18,22,14,20],[7,3.5,7,3.5],["home","work","home","shop"]),(14,[16,16,26,16],[3.5,7,3.5,7],["clinic","home","work","home"])],grade=1.0,roof="pitched",reference="都市街区の小型縮小ではない農村候補。集落の土地/農地/水源/物流/学校・診療の成立は国別設計後。圃場の収穫量や作物・所有者を仮定しない。"))
for key in MAP:
 if 'S12' not in MAP[key]:MAP[key].append('S12')
