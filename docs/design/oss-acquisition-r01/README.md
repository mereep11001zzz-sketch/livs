# LIVS CPU Cloud技術原本取得 R01（2027-01-02 JST）

基準コミット `f83755553b6654c7cca97091d9da19aa8aea94da`（外部資料90候補の全32章・18基盤への適用評価）。ユーザーの「外部なしにできるように」「体験などが決まった今。必要なオープンソース、技術を全て取得」を反映。**外部GPUサービスを使用せず、GPU認証/課金/計算0件。現在のCloudは物理GPUなし。CPUで制作・検証可能な範囲を広げた。** 外部GPU接続案のローカル試験は撤回済み、サービスに未接続。CUDAが必須の技術をCPUで実行できたとは主張しない。

## 原本の取得（候補の全体領域）

- [99候補の固定版・取得状況](SOURCE-LOCK.json)：90件の選定ソーステキスト取得、5件の上限付きソース部分取得、1件の公式ソース配布（xarray）、1件の個別公開スキル10種、2件はライセンス未成立の参照のみ（AB-CE/abce、openai/plugins）。97候補の仕様・コードが取得済みだが、ライセンス適合・動作・製品採用は段階別。取得数と従来不足99件は無関係。
- 101,234ローカル原本ファイル（xarray配布アーカイブ内部の471ファイルを含む）を台帳化。独立ローカル再照合は100,764オブジェクト（配布アーカイブ1件として算出）、計1,756,014,124 bytesの原本を照合、全一致。[独立照合](INDEPENDENT-LOCAL-VERIFICATION.json)
- GitHub上の固定必要情報：repo/commit、正規化した各ファイルの内容集約SHA-256、[選択パス復元アーカイブ](SELECTIONS-ARCHIVE.json)、[再取得スクリプト](rehydrate.py)。第三者コード・データ原本1.75GBをLIVSのリポジトリへ無条件に転載しない。ローカルの原本を同じ固定コミットから復元・照合できる。
- ソース取得はGit partial clone、コード・文書・ライセンスのsparse checkout（重み、動画、音楽、キャラ、素材データは対象外）。外部依存の自動スクリプトや本番導入なし。ライセンスは原本表示を確認した初期ゲート、依存物・モデル・素材・個別用途の権利確認は別。本番エンジン採用・新資格0。
- [全32章・18共通基盤と取得候補の接続](COVERAGE.json)。すべての章に候補を割り当てた。必要なOSSの探索を全体に広げたが、将来の新機能・第三者コードの妥当性を「全て解決」とみなさない。科学モデル、経済・司法・体験・年齢・社会・実物理の独自設計は別工程。
- 植物・菌類・生態：OpenAlea L-Py/PlantGL/Adel、Virtual Ecosystem、AquaCrop等。生態や成長、可視形状の参考候補。病原体の操作や現実に有害な技術は対象外。動物は種別モデルと動作データを今後独自取得・検証。装備・所有は架空ゲームの非機能的外観、有限物体ID/保管のみ。
- 自然・供給：ClimaAtmos、Oceananigans、MITgcm、CICE/Icepack、pysheds、WNTR、EPANET等。世界の気候や供給の認定は未成立、研究原本はR08の独立参照へ。
- 生活・社会・産業：Mesa、OpenFisca、OR-Tools、NetworkX、SUMO/OSRM、PyPSA、pandapower等。既存の自律意思や制度をテンプレートに置換しない。
- 造形・物理・表示：Blender Skills、Ajian、gait-motion-lab、OpenSim、Jolt、Recast、Manifold、CAD/材質、meshoptimizer、Tracy等。既存独自エンジン主権を維持。

## CPU実行環境で成立した範囲

|対象|実際の結果|
|---|---|
|Blender 5.3.1 (Linux)|公式配布のSHA-256照合、既存4.3.2とは別に取得。R05の2案・33+33部品をCPUでGLB読込→書出→再読込。全メッシュID一致、境界最大差0m。[A](evidence/A-alt78/probe.json)／[B](evidence/B-full-test-room/probe.json)。|
|Python/C++環境|独立venv・CMake 4.5.2・Ninja 1.13.2、[直接依存版](requirements-cpu.txt)・[解決済みパッケージ](requirements-cpu-resolved.txt)・[PyPIメタデータ](PYPI-LOCK.json)。既存ホストのnumpy等は別。|
|CPU実用小試験|[11検査](evidence/CPU-PACKAGE-PROBE.json)（FEM、幾何、経路、供給台帳、単位、数値解析等）、[4セル合成流出保存](evidence/WATERSHED-PROBE.json)。LIVS実源・実気候・人体の合格ではない。|
|Jolt CPU C++|初回設定で欠落したテキスト図を源から取得し、147ビルドステップを完了、公式HelloWorldの球と床の接触・停止を実行（末尾Step48、位置0.48、速度0）。[ビルド記録](logs/jolt-build.log)・[実行ログ](logs/jolt-hello.log)。既存W142置換・全身や車両の性能合格ではない。|
|meshoptimizer CPU|自作の6三角形8頂点の再順序化、向き付き面の集合と頂点ID範囲保持。[結果](evidence/MESHOPT-PROBE.json)。LIVSのLODや動作の正式認定ではない。|
|再取得|別フォルダへ gait-motion-labを固定コミットから再取得して選択テキスト33件の集約SHA一致。[記録](logs/rehydration.log)。全99のローカル独立照合とは別。|

## 外部なしの環境設計

1. CPU Cloudの開発ワークスペース内に独立した制作環境（Blender 5.3.1・Python venv・C++）を固定。管理型マシンに実GPUを追加できないこととソフトウェア環境構築を区別する。
2. 手続き的造形、CPUレンダリング、CPU物理・FEM・数値解析、CPUで可能な学習・推論を優先。既存Cloudで描画や計算の予算を測り、LOD/群集化/局所詳細化で軽量化。GPU必須のモデルは依存・精度・性能を評価してCPU対応/独自手法に切り替え、CUDA実行の代用だとは宣言しない。
3. 直接GPU必須のMundus/TRELLIS等の重みは取得なし。外部サービスやGPU費用は発生なし。推論モデル/開発エージェントの計算とゲームや研究計算を混同しない。
4. 実装時には上流のライセンス、テスト用原本、性能の合格条件を固定し、個別に採否を決める。Cloud内のCPU基準から出発し、Windows最終実機/FPSは未成立のまま維持。
5. 公開資料の画像・映像・モデルを目的物とみなさない。原創のLIVS資産を制作し、正確な寸法・機能・権限・実状態へ接続する。

## 使い方・次の作業

[取得ロジック](acquire.py)のスナップショットと[現在の厳密復元](rehydrate.py)を区別する。初回取得は最新の公開HEADを取得、再開/別Cloudでは固定ロックから復元する。ソース選択アーカイブを分割Base64から復元する機能はrehydrateに実装済み。例: `python rehydrate.py --repo na-bey/gait-motion-lab --destination ./isolated-sources`。全件は `--repo ALL`。必ず作業用の新しい取得先を指定する。実行環境のBlender配布URL・ハッシュとPython依存を固定した上で、現在の4系統に必要な順で役割別の比較試験を行う。

現在地03–04（世界成立・代表実証／R07の後）。この回は横断支援基盤の取得とCPUソフト環境の準備であり、R08本体の統合実証ではない。次は同じR07家具・身体・自然・供給の入力を使い、R08の基準を評価しながら新規候補を段階的に実行する。既存32章、18基盤、99不足、125技能候補・既存3限定認定を上書きしない。正式閉鎖0、新規認定0。

## 全体図と環境復元

![進捗図](LIVS-OSS-acquisition-R01.png)

新しいCloud作業環境では [bootstrap_cpu.py](bootstrap_cpu.py) を使って独立CPU用Blenderと[版固定のPython依存](requirements-cpu-repro.txt)を構成できる。現行作業場所では既に公式配布照合・CPU実行済み。ただし **新規Cloudへの同一環境再構築は未実施**。bootstrapはソフトウェア環境準備でありGPUを作る機能ではない。
