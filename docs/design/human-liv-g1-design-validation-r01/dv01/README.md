# ヒトリヴ設計検証 DV01

作業枝 `work/livs-g1-design-validation-r01`。起点 `a75259de77c13d53f226f7858a8a1692f8fa199f`。2026-12-24 JST の [本人決定 B](../README.md) に基づく中間原本。採用原画の変更、製品モデル、実ゲームの合格は含まない。実ゲームは 0/115。

[初版の指摘と再検査](qa/review-r01.md) ／ [追加決定と補完四面](views/README.md)

## r01 の中間結果

空シーンから別々に設計した成人の身長は M01 が 1800 mm、F01 が 1700 mm。フレーム1の自然立位と2のAポーズで同じ体表を調べる。初回の保存では、眼窩・眼球と周囲の面の検査で修正点を確認した。男性は眼球と目頭近くの交差、女性は両眼の極の面の向きに問題がある。いずれも技術・外観は未合格。原画にない横顔や後頭部、奥行と内部の提案も未採用。

[受入時の実動作と資料](START.md) ／ [座標と撮影の取り決め](CONTRACT.md) ／ [独立検査](qa/README.md)

[初版保存点](https://github.com/mereep11001zzz-sketch/livs/tree/04513df7026d9ea796f7a3600beef118a8e2f762/docs/design/human-liv-g1-design-validation-r01/dv01) の `source.blend` は作者の出力。撮影・計測用の `r01/study.blend` は同じ形状にカメラ、照明、非表示の関節中心案を加えたもの。Blender 4.3.2 で開く。GitHub のプレビューには対応していないため、該当版を取得してファイルを開く。

|r01|四面・顔・断面|編集用|同じ体表に撮影条件を追加|台帳|独立検査|
|---|---|---|---|---|---|
|M01|[比較図](M01/r01/review.jpg)|[初版原本](https://github.com/mereep11001zzz-sketch/livs/blob/04513df7026d9ea796f7a3600beef118a8e2f762/docs/design/human-liv-g1-design-validation-r01/dv01/M01/source.blend)|[撮影版](M01/r01/study.blend)|[寸法](M01/r01/measure/dimensions.json)・[全断面](M01/r01/measure/sections-1.csv)|[監査](M01/r01/audit.json)・[顔](M01/r01/comparison/face.csv)|
|F01|[比較図](F01/r01/review.jpg)|[初版原本](https://github.com/mereep11001zzz-sketch/livs/blob/04513df7026d9ea796f7a3600beef118a8e2f762/docs/design/human-liv-g1-design-validation-r01/dv01/F01/source.blend)|[撮影版](F01/r01/study.blend)|[寸法](F01/r01/measure/dimensions.json)・[全断面](F01/r01/measure/sections-1.csv)|[監査](F01/r01/audit.json)・[顔](F01/r01/comparison/face.csv)|

各28枚の実レンダーは [男性](M01/r01/renders) と [女性](F01/r01/renders)。両者とも立位182断面、Aポーズ35断面。全断面の座標は `measure/sections-1.npz` と `sections-2.npz`、断面の原点と軸は同名 JSON に残した。骨格と外形は別。周径には凹凸を含み、手・胴・腿の別輪郭を足さない。耳介を横断する部位は耳を含む。Aポーズでの体表包囲体積変化は男性 +0.65%、女性 +0.21%。質量や筋肉量ではない。

実レンダーを格子上で読んだ点は `render-points.json`。瞳2点を各人の位置合わせに用い、原画に戻した座標での残差の中央値は M01 が3.8 px（35点）、F01 が4.0 px（31点）。目印の描画位置は計918点で最大0.39 px以内。撮影の計算が合っていても外観上の修正点がある。女性の画面右の耳の外周は、原画で髪から見える下縁と、頭髪を外した画像の最大外形では対応位置が異なる。差を消すために耳を下げない。

初回の検査で両者とも体表は各1連結で境界辺なし。男性の両眼の干渉、女性の左右各288辺の面向き矛盾は修正対象。原本と撮影版の２姿勢の形状照合に差はない。`crosscheck/source_report` の失敗理由は、読み込み元に不具合があったため（`source_defects`）。灰色の版を先に確認し、上まぶた・頬、鼻口の面、耳根後縁、肩と脇、手指・足趾の造形も次版で見直す。
