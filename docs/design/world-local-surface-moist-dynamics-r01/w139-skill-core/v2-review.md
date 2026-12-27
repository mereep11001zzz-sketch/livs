# qualify-v2 独立前向き評価（17件）
v1原本・レビューの変更なし。独立スクリプト v2-independent-test.py から subprocess 実行。成功0/拒否1/不正入力2を生ログで記録。

## 改善した点
- 正常な限定数値記録は通過。数値閾値違反、boolean/数値の混同、Infinityのle比較、型不正selector、source実体ハッシュ不一致、独立レビューゲート欠落、外部contract/reviewピン変更は全て拒否。
- 実W139 Tの限定トポロジー結果（非2辺0・向き不一致0、保存されたT-results.jsonの値のみ）では範囲限定契約が通過。これはこのツールが値を読めたという証明で、当該形状の独立再計算や正式採用ではない。
- Tの外観FAILを正式に記録した全範囲契約は拒否。記録とreceiptのPASSラベルを偽装しても、実際の外観FAILを記載したJSONを使う場合はcriterion不一致で拒否する。
- v1で問題になった単なる自己申告contractと証拠のdigestに加え、外部pinと具体criterionが追加されたため、限定された封筒検証としては明らかな改善。

## 残る具体的な弱点（実際にexit0）
1. Python標準JSON parserは非標準Infinityと重複キーを受理する。eqでInfinity==Infinity、同じmetricキーを9と0で重複させると通過した。
2. eqはroot値の型だけを同一判定するため、入れ子値で[False]==[0]を通過させる。scalar eqのみに制限するか、型を再帰的に比較すべき。
3. 保存されたJSONに目的metricが存在すれば、そのJSONのsource SHA・単位が無関係でも追加criterionがない限り通過する。測定生成工程・ツール版・対象・単位・範囲・coverageを契約の必須検査として明示し、独立再計算または信頼済み実行receiptを要求すべき。
4. 実Tの外観不合格報告SHAを持つ新しい偽のPASS JSONと、それを肯定する新しい捏造receiptのSHAを「信頼された外部ピン」として渡すと通過した。これはツールが宣言した外部信頼境界。外部pin自身を製作者が指定できる運用では独立性がないため、信頼済みレビュー記録サービス/権限とロック済み契約が必要。
5. 数値の角度・体積・形状一致は、人体の外観や成立を証明しない。目視のレビューについては、実メッシュハッシュと実図を結んだ独立人間/レビュアー証跡と観察内容を保存する。見た目を数値proxyだけで置換しない。

## 結論
v2は「外部信頼ピン＋狭い事前契約の記録検証器」として限定採用候補。正式スキルの100%合格を単独保証しない。JSON strict parsing（重複/NaN/Infinity拒否）、スカラー有限型・閾値単位・測定のsource binding、実行再現・独立確認を足してから再検査。T自体は外観不合格・内部支持未合格のため正式採用しない。

再実行: python v2-independent-test.py。全結果 v2-independent-test-results.json。v2原本と新規3ファイルのSHAを v2-independent-sha256.txt に記録。
