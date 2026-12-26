# WORLD131｜座標・時刻・個体IDの境界検証
固定元: `ee9915224f9f28dfdd195f54ce4dc89c84675bfe`。設計用の検査データ。製品コードや正式な国・街区・人口を更新していない。

## 方向・単位を固定する
W130 EX01原本の X東 / Z北 / Y上・mを保つ。地域ENUを E,N,U として、仮の街区中心 EX01 (100,0,80)m を原点にする。EX01→ENU は (X−100,Z−80,Y)、ENU→native候補は (E,U,−N)。両者の変換を一度だけ実施する。前者は行列式−1、後者は+1。glTFや人体ローカル軸の変換は別処理でありここに重ねない。engine/src/world.cpp の既存試験は north edge を step(0,-1) で移動する。world.hpp の世界端±6000mm、水平Pointのみ、tick uint32は依然小規模previewである。画面に映る実街区全体や高さ対応を証明していない。
- 非対称の独立マーカー EX01(101,3,82) → ENU(1,2,3) → native(1,3,-2)m / 水平(1000,-2000)mm。単純な往復だけでは符号反転バグを見逃すため絶対方向判定を追加。
- D-HOME南入口原本 EX01(24,0,108)→ENU(-76,28,0)→native(-76,0,-28)m。入口内側+1.2mは北でnative Zが減少、外側は増加。元建物範囲も確認した。これは向き検査であり、扉の幅や実動作は街区・家具担当の検査に委ねる。
- 実W131街区と生活保存の8人の場所IDは入口アンカーに接続。室内の本人座標はnullのまま。街区の世界中の位置は根担当の別候補でありこの検査では未割当。

## 実W108 raster照合
固定Gitの1500×3000実候補配列（4,500,000セル）を全数デコードし、177 country候補IDを台帳と比較。173 C7、174 unresolved islands、0 water/unassigned は国ではない。175=P143 サーヴェル (Oman)、176=P144、177=P145、178=P146、179=P147 の実4,043セル。数値209はPAN detached 545セルであり国ではない。8種類のdetached全697セルは保留のまま保持。W106辞書・未定義コードを拒否。地域の気候/地理・人口・水供給等の採用とは別。

## 時刻・再読込
W101 Counterのdecimal stringを維持。world_time_usとworld_minは60,000,000us/分。tick_id・commit_seq・action_seconds・bio_time_usは別値。JS安全整数上限を超える9,007,199,254,740,993を保存・再読込して精度保持。世界ID・分岐ID・個体ID・所有者・入口座標をダイジェスト照合。60現実秒の休息は通常の12倍進行（720世界秒）のみ、別途スキップなし。年56日・月独立、実身体行動秒とは別。W101の元schemaのCounterとTimeRefのrequired項目も実ファイル照合済み。成長率や生理回復量はこのfixtureでは計算せずbio時間は不変の例。
W131生活担当の実8個体の保存と ID・時計・場所の結合も別検査。世界全体、実時間ネットワーク、分散保存、実ゲーム・実人体・実プレイヤー操作・国別容量は未検証。

## 実行
`python bridge.py --repo <fixed-commit available repo> --cache <optional sources directory>`。NumPyと標準Python。Git固定pathから再現する。source_provenanceに各Git blobとSHA256。次に同階層の4担当出力が揃った状態で `python cross-lane.py`。bridge-results.json 35/35、cross-lane-results.json は担当データのハッシュと照合結果。2つの検査は設計入力の検査に限定し、既存115人受入やゲーム合格には加算しない。
