# ヒトリヴ H02　眼瞼と眼窩の造形検証 R01

**内・中・外をつないだ二重幅と、皮膚が折れを覆う量は、同じ人の形を保ちながら変えられた。** ただし折れを隠しても、上瞼に別の谷が残る。とくに瞬きの途中と目尻側で目立つ。一重・奥二重の見本や人体の完成品としての採用は保留。

[視線と瞬き　4秒](media/H02-motion.mp4)　／　[全面被覆のスロー比較　4秒](blink/H02-blink.mp4) ・ [16時刻の結果](blink.md) ・ [測定範囲の影響](blink/bounds.png)　／　[数値と判定理由](results.md)　／　[編集と再現](reproduce.md)　／　[事前の判定条件](protocol.md)　／　[全ファイルの照合表](SHA256SUMS)

![左が原画Bの成人男女、右が新しく構成した目周囲の中立静止形。髪や顔全体は含まない](media/tone/reference.png)

上の右列は目頭に面を追加し、眉と肌の材質を調整した**開眼静止専用**の候補。髪の影・眉間や頬の量感・目頭の境界・目に映る光に差がある。映像は前の段階の中立形を使った。正面に見えない形や眼窩内部は仮説。女性の一重の補完図は折れが残るため、数値・色・形の入力に使っていない。人体実寸、医学的妥当性、同一人物性を認定する資料ではない。

## 見たいものから開く

|用途と原本の範囲|M01 成人男性|F01 成人女性|
|---|---|---|
|[材質を移した動作形](action.md)。目頭に追加面なし|[Blender](action/M01-base.blend) ・ [比較](action/view/M01-pair.png)|[Blender](action/F01-base.blend) ・ [比較](action/view/F01-pair.png)|
|上の静止形。開眼のみ|[Blender](tone/M01-tone.blend) ・ [等倍](media/tone/M01-base-front-001.png)|[Blender](tone/F01-tone.blend) ・ [等倍](media/tone/F01-base-front-001.png)|
|眉・睫毛・内部支持を修正した動作形|[Blender](focus/M01-base.blend) ・ [視線と閉眼](media/M01-blink.png)|[Blender](focus/F01-base.blend) ・ [視線と閉眼](media/F01-blink.png)|
|映像と同じ比較元。内部交差あり|[Blender](originals/M01-base.blend) ・ [6時刻×3形](media/M01-synchronous.png)|[Blender](originals/F01-base.blend) ・ [6時刻×3形](media/F01-synchronous.png)|
|全面被覆で瞬き途中から折れを解放|[Blender](glide/M01-mono.blend) ・ [3案](media/M01-interval.png)|[Blender](glide/F01-mono.blend) ・ [3案](media/F01-interval.png)|
|全面被覆の瞬きの比較元|[Blender](focus/M01-mono.blend) ・ [16時刻](blink/overview.png)|[Blender](focus/F01-mono.blend) ・ [16時刻](blink/overview.png)|
|目尻だけを露出させる中立候補|[Blender](paired/M01-taper.blend) ・ [比較](media/M01-paired.png)|[Blender](paired/F01-taper.blend) ・ [比較](media/F01-paired.png)|

Blenderでは自動スクリプト実行を無効にして開く。本人の左眼は正面画像の右。動画を開けない場合は上表の6時刻の図と[動作曲線](media/tracking.png)で確認できる。単位は全て設計用の仮のmm。

## 判定を分けた結果

|項目|検査できた範囲|残った問題|
|---|---|---|
|原画に対する見た目|[読取位置](media/focus/landmarks.png)は仕上げ後、各16/16が設定半径内。[原画の13か所](media/tone-regions.png)のRGB差はM01で10か所、F01で8か所減少|合わせ込み済みの正面。眉頭・眼窩の陰など悪化した局所あり。独立した外観採点は保留|
|形状と個体差|32入力 × 2人 × 両眼の[128比較](data/axes/sensitivity.csv)で選択した量の低・高を区別。左右差・片側操作・複合を保持|全組合せ・年齢・家系・顔全体とは接続していない|
|局所のひだと厚み|正面遮蔽と断面経路を61点で分離。閉眼時の逆行断面をM01で81、F01で117から各0まで削減|解放時の最大変位が増加。中間フレームと目尻に線。瞼縁の距離は組織厚の代用には不十分|
|支持と接触|仕上げ版で1,720眼時点を検査。確認窓内で眉の埋没・挙筋側と支持脂肪の眼窩交差を解消。[眼角の344件](data/docks.csv)は両端だけが接続|比較元の内部・毛には交差がある。目頭の追加面は閉眼未試験。圧力・涙膜・連続時刻は未確認|
|編集・保存|[159件の検査](data/edits/edits.csv)に範囲外128件と、片側だけ成立しない複合入力の拒否を含む。同じ確定入力に復帰|試験コードでの状態遷移。操作画面・実ゲーム・全身は未実施|
|負荷|[30状態](data/lod.csv)で開口輪郭の最大弦誤差0.0334。変更中の軽量形生成の中央値51.3 ms|外周では同じ割合の弦との差が約1.53。CPUの経過時間だけで即時操作の合否を決められない|

## 形と動作を見比べる

|同じ人の入力と比較目的|M01|F01|
|---|---|---|
|制作途中からの変化|[灰色・彩色](media/M01-iterations.png)|[灰色・彩色](media/F01-iterations.png)|
|正面・左右斜め・左右側面・上下・裏・別光|[10方向と条件](media/M01-views.png)|[10方向と条件](media/F01-views.png)|
|二重の幅・被覆・曲線|[6形](media/M01-folds.png) ・ [61点](media/M01-width.png) ・ [縦断](media/M01-cover.png)|[6形](media/F01-folds.png) ・ [61点](media/F01-width.png) ・ [縦断](media/F01-cover.png)|
|片側編集と複合|[正・斜・拡大](media/M01-edits.png)|[正・斜・拡大](media/F01-edits.png)|
|内部・縦横断・接触|[層](media/M01-anatomy.png) ・ [断面](media/M01-sections.png) ・ [開閉](media/M01-contact.png)|[層](media/F01-anatomy.png) ・ [断面](media/F01-sections.png) ・ [開閉](media/F01-contact.png)|
|内部と眉の修正|[前後](media/M01-finish.png) ・ [支持](media/M01-supports.png)|[前後](media/F01-finish.png) ・ [支持](media/F01-supports.png)|
|部分被覆で初めに失敗した取り付け|[前後](media/M01-hood.png) ・ [断面](media/M01-hood-cuts.png)|[前後](media/F01-hood.png) ・ [断面](media/F01-hood-cuts.png)|
|眉の隙間を抑えて再試作|[前後](media/M01-paired.png) ・ [谷](media/M01-paired-cuts.png)|[前後](media/F01-paired.png) ・ [谷](media/F01-paired-cuts.png)|
|全面被覆の途中と閉眼|[前後](media/M01-interval.png) ・ [断面](media/M01-interval-cuts.png)|[前後](media/F01-interval.png) ・ [断面](media/F01-interval-cuts.png)|
|目頭・鼻側の頬・肌|[3形](media/M01-corner.png) ・ [断面](media/M01-corner-cuts.png) ・ [色](media/M01-tone.png)|[3形](media/F01-corner.png) ・ [断面](media/F01-corner-cuts.png) ・ [色](media/F01-tone.png)|
|軽量・高精度・差分|[4組](media/M01-preview.png)|[4組](media/F01-preview.png)|

### 単独入力の低・基準・高

|個体|E01〜08|E09〜16|E17〜24|E25〜32|補足|
|---|---|---|---|---|---|
|M01|[眼球と開口](media/atlas/M01-01.png)|[縁と幅](media/atlas/M01-02.png)|[厚みと支持](media/atlas/M01-03.png)|[虹彩と毛](media/atlas/M01-04.png)|[側面](media/atlas/M01-05.png) ・ [下斜め](media/atlas/M01-06.png) ・ [内層](media/atlas/M01-07.png)|
|F01|[眼球と開口](media/atlas/F01-01.png)|[縁と幅](media/atlas/F01-02.png)|[厚みと支持](media/atlas/F01-03.png)|[虹彩と毛](media/atlas/F01-04.png)|[側面](media/atlas/F01-05.png) ・ [下斜め](media/atlas/F01-06.png) ・ [内層](media/atlas/F01-07.png)|

[設計上の意味](../human-liv-part-decomposition-r01/h02-eye-variation-r01/axis-ledger.csv) ・ [この試験で変えた量](inputs/study.json) ・ [測り方](inputs/targets.csv) ・ [実画像との対応](data/axes/renders.csv)。32入力をすべて画面で直接操作させる想定は置かない。

## この試験の境界

設計起点 `fce053c62b1493c76842658ab6485d6f1463e55b`。専用枝 `work/livs-h02-eyelid-validation-r01`。独立した2人の目周囲を空のBlenderから新規に生成。工具・比較方法を含む非製品の設計試験で、採用原画・G1・過去の人体や衣服・エンジン・本番コードに変更はない。外部完成モデルや補完図の転記、音源、課金、Windowsへの導入もない。Nano由来の手順は[使用内容と再生成記録](reproduce.md)を参照。真の独立A/Bは行っていない。スキル・人体・製品への正式採用は保留。実ゲーム **0/115** は変更なし。
