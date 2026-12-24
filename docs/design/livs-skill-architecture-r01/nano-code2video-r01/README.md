# NVIDIA Nano Skills｜LIVS向け技術学習・試験 R01
2026-12-24。本人提供 [Code to Video, but Nano](https://nanolize.github.io/nanolize-code2video-page/#wandering-earth-elevator) を読み、NVIDIAの実スキル、レンダラ別手順、実例ソース、ライセンスと限界まで確認。LIVSの20登録スキルへ2候補を追加する。あくまで技術学習であり既存ゲームの一括書換・既成モデルの流用、映像作品の再現はしない。

## 1. 一次資料と確認結果
- [NVlabs/nanolize 固定commit](https://github.com/NVlabs/nanolize/tree/e9a8f1cde0f42a4d872ef262871bb54c50eaa5dc)、[Apache-2.0 license](https://github.com/NVlabs/nanolize/blob/e9a8f1cde0f42a4d872ef262871bb54c50eaa5dc/LICENSE)。NVIDIA公開の[一般コード技能](https://github.com/NVlabs/nanolize/blob/e9a8f1cde0f42a4d872ef262871bb54c50eaa5dc/nano-skill/nano-coding/SKILL.md)、[プロシージャル映像技能](https://github.com/NVlabs/nanolize/blob/e9a8f1cde0f42a4d872ef262871bb54c50eaa5dc/nano-skill/nano-code2video/SKILL.md)を読了。
- [Code2Video実例ソース固定commit](https://github.com/nanolize/code2video-nano/tree/701287507fbae9b01802431abd4f904e9cea17bf)。提出ページには21種類・23比較とあり、プロジェクトの[README](https://github.com/nanolize/code2video-nano/blob/701287507fbae9b01802431abd4f904e9cea17bf/README.md)は公開版の全レンダーが再実行確認済みではない旨を説明。公開側の報告平均はソーストークン51.4%減、セッショントークン68.7%減、推定費用53.2%減（LIVSの実績ではない）。
- 本人が指定したWandering Earth Elevatorについて[一覧CSV](https://github.com/nanolize/code2video-nano/blob/701287507fbae9b01802431abd4f904e9cea17bf/sources.csv)上は基準26ファイル→技能側3ファイル。[技能側scene.py](https://github.com/nanolize/code2video-nano/blob/701287507fbae9b01802431abd4f904e9cea17bf/wandering-earth-elevator/with-skill/scene.py)でカメラの時間表、生成関数の共通化、材質ノード組立、シード、撮影制御を確認。[技能側render.sh](https://github.com/nanolize/code2video-nano/blob/701287507fbae9b01802431abd4f904e9cea17bf/wandering-earth-elevator/with-skill/render.sh)はフレーム数、画像サイズ、時間差、符号化結果を検査している。映画の内容・具体的CG形状・コード・音源を転用せず一般技術だけを参照する。実例ソース別リポジトリのライセンスは確認できなかったため転載しない。GPUを前提とする本来の45秒1080pをLIVSのCloudで再現したわけではない。
- [Product mode公式](https://github.com/NVlabs/nanolize/blob/e9a8f1cde0f42a4d872ef262871bb54c50eaa5dc/docs/product-mode.md)は元機能や映像を先に固定して検査し、見かけの一致と厳密一致を区別するアプローチ。CLIの自動全体書換/外部runner/追加依存は未導入。将来も隔離された作業枝・検証コストと権限を確認してから。

## 2. LIVS専用化の判断
|取得した技術|適用|改変してはいけない事項|
|---|---|---|
|共有関数・可変値・撮影/状態表、一つの再現経路|部位生成、マテリアルノード、局所差の一括比較、同一3D多方向レンダー|骨・筋・皮膚・可変軸の意味ある分離・個体差、原画作風、部位の接続を消さない|
|固定版・乱数・時間、実フレームの照合|同じ入力の造形・静止/動作の再生成、画像比較|意図した自然な差を定数化しない。実物/計測・UI/ゲームの証拠の保存義務|
|少数の重点フレーム→視認→原因修正→本出力|顔のまぶた/頬/鼻、体幹・手足の原画照合と立体感、髪布の評価|少数フレームで本検査を省略しない。Persistentで合格まで修正、技術と視覚の別判定|
|重複構造排除、既存機能の維持、計測|ゲームコードと独自エンジンの最適化|短さだけを評価しない、意味のある分割・API・安全・性能・永続性・ドキュメントは保持|
[実装候補スキル: lean engineering](../../../../.agents/skills/livs-lean-engineering/SKILL.md)、[procedural lookdev](../../../../.agents/skills/livs-procedural-lookdev/SKILL.md)。元の少ないファイル/補助資料排除をLIVS全体には適用しない。既存設計マップのR02/R03/R05/R08/R15と協働。外部スキルをそのまま全ディレクトリにコピーせず、必要な原則を独自に記述し、固定リンクと利用範囲を保持。

## 3. 独立した小規模の実Blender検証（予備）
実験機：Dot Cloud上のBlender 4.3.2 Cycles CPU、240×160、8 samples、同じseed/光/カメラ/幾何を固定。LIVS向けの抽象的な曲面・コア部品の自作手順を、繰り返し記述と共通化/データ表の2方式で独立プロセス実行。元の人間モデル、参照作品、外部資産、音声は不使用。実ファイル：[基準](fixture/baseline.py)、[共通化](fixture/compact.py)、[検査](fixture/verify.py)、[数値結果](fixture/result.json)、[比較画像](fixture/comparison.png)。

![抽象曲面の同じ3視点。上基準／下共通化](fixture/comparison.png)

- 4,206 bytes → 3,021 bytes（28.17%減）、110行→82行。これは**文字バイトの削減**であり、正確なモデルセッショントークンやGPU高速化、費用ではない。
- 別実Blenderプロセスの3画面のRGBデコード差：全チャネル0。幾何数/位置/スケール/材質/カメラ行列の限定manifest一致。PNG圧縮ファイルのSHAは別（画素一致とバイト一致を区別）。同じ生の出力に文字列/テーブルの手順を減らせる例を確認した。
- 低解像度・8 samplesなのでノイズや簡易表面が目立ち、これは人体の自然な造形の見本ではない。人の造形品質、実ゲームの性能、元資料の平均節減、独立したエージェントのスキル有無の成果効能は未検証。試験作成者が両方のコードを書いた故に独立ブラインドA/Bではない。ユーザーが望む高品質出力では、原画・材質・内部構造・動作・独立採点を引き続き検証する。
再現：Blender・Python・Pillow/NumPyがある独立環境で `cd fixture; LIVS_OUT="$PWD/baseline" blender -b --python-exit-code 1 -P baseline.py; LIVS_OUT="$PWD/compact" blender -b --python-exit-code 1 -P compact.py; python verify.py` を実行。固定版の出力画像は比較図と数値で保管。

## 4. Cloud正式評価（未実施）
現在のG1人体検証と衣服検証を重複起動しない。次の空き枠でLIVS独自の顔面局所/接続、衣服・毛・材質・複数ポーズ、独自エンジンの実描画の小規模課題を、承認済み仕様・同一時間/工具/モデル/思考設定で独立A/B。同一入力と隣接面・局所断面・関節/表情・性能・保存の検証、独立レビューを実施。削減率より原画と自然さ・機能の合格が優先。モデル視覚の合格には比較画像だけでなく編集原本・実寸・実運動・実ゲームの証拠が必要。ユーザーのWindowsへの導入は不要。

2候補SKILL.mdを公式 skill-creator の quick_validate.py で形式検証し2/2件成功。Cloudにおけるネイティブ起動・成果効能は未検証。
