# ヒトリヴの全115方針を実ゲームで確かめる受入れ表 R01

2026-12-24 JST。起点 eedfe52312d77c983ea924c2efe084bb50b52494。ユーザーが決めたHL-F01〜115をそのまま維持。最新の家計・家庭役割分担・報酬/交渉・応募/採用/独立・経営/委任・価格形成・地域別通貨・決済手段・借入/返済・税/保険/給付/公共サービス・所有と利用権・別世界への参加・グループ開始関係・世界設定途中変更・自動/手動保存/復旧の決定まで含む。**115方針に比較手順・期待結果・必要証拠・未達要因を割り当てた。実ゲーム合格は0/115（全て未実施）。** 造形、仕様詳細、閾値、技術、実機、性能の合格をこの表の完成と混同しない。

![9領域の進捗地図](coverage.svg)

[全115行の実ゲーム受入れ台帳](acceptance.csv) ／ [体験の決定正本](../01-human-liv-life-foundations.md) ／ [統合制作正本](../human-liv-production-master-r01/README.md) ／ [18対象の合否](../human-liv-integration-r01/completion-matrix.csv)。

## 領域別に比較する
| 領域 | 割当数 | 実ゲーム合格 | 既存の設計証拠（人工/非人体/案） |
|---|---:|---:|---|
| H01 身体生理・健康と適応 | 14 | 0 | [muscle-quant-r02](../human-liv-muscle-quant-r02/README.md)・[organ-volume-r02](../human-liv-organ-volume-r02/README.md)・[skin-quant-r02](../human-liv-skin-quant-r02/README.md)・[ui-contract-r03](../human-liv-ui-contract-r03/README.md) |
| H02 同一個体・成長・加齢・継承 | 10 | 0 | [face-identity-r04](../human-liv-face-identity-r04/README.md)・[age-quant-r02](../human-liv-age-quant-r02/README.md)・[variation-quant-r02](../human-liv-variation-quant-r02/README.md)・[entry-ui-r01](../human-liv-entry-ui-r01/README.md) |
| H03 個性・判断・関係・記憶 | 21 | 0 | [action-contract-r01](../human-liv-action-contract-r01/README.md)・[ui-contract-r03](../human-liv-ui-contract-r03/README.md)・[communication-r01](../human-liv-communication-r01/README.md)・[entry-ui-r01](../human-liv-entry-ui-r01/README.md) |
| H04 学習・発明・技能の応用 | 10 | 0 | [learning-r01](../human-liv-learning-r01/README.md)・[craft-ui-r01](../human-liv-craft-ui-r01/README.md)・[action-contract-r01](../human-liv-action-contract-r01/README.md) |
| H05 全身制御・操作・協力 | 13 | 0 | [motion-control-r01](../human-liv-motion-control-r01/README.md)・[hand-foot-quant-r02](../human-liv-hand-foot-quant-r02/README.md)・[action-contract-r01](../human-liv-action-contract-r01/README.md)・[transfer-contract-r01](../human-liv-transfer-contract-r01/README.md) |
| H06 外見・髪・衣服と創作 | 12 | 0 | [hair-quant-r02](../human-liv-hair-quant-r02/README.md)・[cloth-quant-r02](../human-liv-cloth-quant-r02/README.md)・[craft-ui-r01](../human-liv-craft-ui-r01/README.md) |
| H07 感覚・言語・音声 | 6 | 0 | [head-quant-r02](../human-liv-head-quant-r02/README.md)・[communication-r01](../human-liv-communication-r01/README.md)・[organ-volume-r02](../human-liv-organ-volume-r02/README.md) |
| H08 生活・仕事・社会 | 16 | 0 | [social-ledger-r01](../human-liv-social-ledger-r01/README.md)・[learning-r01](../human-liv-learning-r01/README.md)・[action-contract-r01](../human-liv-action-contract-r01/README.md) |
| H09 表示・入出力・実行・管理 | 13 | 0 | [ui-contract-r03](../human-liv-ui-contract-r03/README.md)・[entry-ui-r01](../human-liv-entry-ui-r01/README.md)・[social-ledger-r01](../human-liv-social-ledger-r01/README.md)・[transfer-contract-r01](../human-liv-transfer-contract-r01/README.md) |

既存リンクは固定起点のREADME全19件を取得して確認した。これらは各領域全体の参考であって個別ケース合格ではない。

## 第三者が実行できる証拠の契約

1. 個別HL-G番号、元HL-F、入力版（コミット・原本/素材のハッシュ）、機材、世界設定・時刻・個体ID・シード・初期セーブ、操作/イベント列、比較対照・変更変数・固定変数、期待状態/測定単位/許容値を試験前に固定。数値が未決なら「試験条件未確定」。原画同一性・造形・材質・動作・状態・判断・社会・UIを別の判定とする。
2. 各HL-Gについてゲームの実動作を比較する。動画・画面・数値、観測者が見た状態と実物の状態、操作/結果ログを同じビルドと同じイベントIDにひも付ける。通常・境界・故障・拒否・復旧と再実行を、それぞれ必要に応じ追加。失敗を期待して検知するテスト結果とゲーム内の行為成功を分ける。
3. 設計上の意図は数値条件に落とす。例：個体差は片方の入力だけ変えた対照、取引では整数保存、人体接触は基準原本と局所の実寸/負荷/侵入量、自然な動きは動画/関節/接触/同一性を審査。具体測定閾値が未定なら採用・合格を宣言しない。
4. Codex Cloudの本制作時は既存の18SA/18Vを守る。テスト用の人工状態や非人体を本番モデルとして使用しない。3D原本の同一性・採用作風・身体の独立差、実ゲームの操作と物理を確認。Windows .exeとビルドに必要なデータ、セーブ、性能の実証は別ゲート。
5. 更新・訂正・新しい決定は元台帳のIDを保持して追記し、割当数を機械的に再確認。設計の変更は比較の期待結果/測定条件を更新する。実行されていないケースを推定で合格にしない。

## 再現・証拠管理上の不足

受入れ表は手順の入口であり、ゲーム実行可能なスクリプト/全115状態仕様の確定入力ではない。特にG1の成人男女同一3D、髪なし/髪あり四面・細部・内部断面・部位別実寸、原画非観測の補完根拠、組織と動作/外見の連続変形、独自実行環境の転送/機能不足は未解決。H03の人格/記憶/関係の具体数値とモデル、H09のマルチ/再接続・Windows性能、H08の制度/価格・役割の具体条件も未決/未実装。**資料集の全合格・人体模型の本制作はまだ宣言しない。**

履歴の115件は採用方向とUIレビュー案を含む。ユーザーの選択済み内容は再確認不要。未決の仕様だけ選択が必要。既決内容の設計・制作準備は自動継続。
