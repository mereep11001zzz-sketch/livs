# LIVS 外部技術調査 R01｜2027-01-02 JST
基準コミット `2b9527e9a3efc3b6f4c2eb6d2145618870fbfe46`（R07）。ユーザー提示13件を読解し、ライブラリ群も含めて全32章・18基盤への適用を検討。**導入・実測・スキル認定・製品承認は0**。新しい資料は採用済み設計原本の変更ではない。リポジトリのライセンス一覧は一次APIの表示値であり、素材・学習重み・依存物を含む個別の権利確認の代替ではない。

## 何が使えるか（13件）
|資料|有用性／使い道|保留条件・一次資料|
|---|---|---|
|[みたき](https://x.com/_mitaki_/status/2138478681039544755)|Tawawa Engine：汎用身体ソフト組織・衣服支持の比較候補|[原本](https://github.com/Cartelet0423/Tawawa_Engine) コードMIT、派生メッシュCC BY 4.0。表面近似・内部質点・拘束、臨床未検証。解剖学・体積保存・全身連成の代用不可。|
|[Ajian Motion](https://github.com/Ajian-Motion/ajian-motion/tree/main/Motions)|日常動作、作業・身振り、演技・モーション再生・骨格リターゲットの比較候補|[NOTICE](https://github.com/Ajian-Motion/ajian-motion/blob/main/NOTICE.md) ソフト・自作例・条件内の出力MIT、[同梱キャラは別条件](https://github.com/Ajian-Motion/ajian-motion/blob/main/licenses/AJIAN-CHARACTER.md)。オリジナル骨格のみ。|
|[ナギ](https://x.com/nagi_aiwatch/status/2138895101825089737)|ゲームOSS20選：Jolt、Recast、Tracy、raylibがネイティブ比較候補。inkは会話表現例、他Web系は補助|[Jolt](https://github.com/jrouwe/JoltPhysics) MIT、[Recast](https://github.com/recastnavigation/recastnavigation) Zlib、[Tracy](https://github.com/wolfpld/tracy/blob/master/LICENSE) BSD-3-Clause、[raylib](https://github.com/raysan5/raylib) Zlib。既存自作エンジンを置換しない。|
|[NVIDIA AI](https://x.com/nvidiaai/status/2138315060007030864)|SceneAnything：映像→独立メッシュ・材質・ラベル・照明、建築・家具・街路・自然物の参照→編集工程|[研究原本](https://research.nvidia.com/labs/rtr/project/sceneanything/)・[論文](https://arxiv.org/abs/2611.25340)。実測寸法・質量・摩擦・権利は別、全システム配布資格は未確認。研究手法参照。|
|[StudioYebisu](https://x.com/studio_yebisu/status/2138055225563029682)|12本：CAD・材質・人体構造・歩行評価・映像制作。SolidCraft、Manifold、Material Maker、MaterialX、human-muscle-rig、gait-motion-labを優先|[Manifold](https://github.com/elalish/manifold)、[MaterialX](https://github.com/AcademySoftwareFoundation/MaterialX)、[human-muscle-rig](https://github.com/robin38n/human-muscle-rig) コードMIT、モデルCC BY 4.0（BodyParts3D表記）、[gait-motion-lab](https://github.com/na-bey/gait-motion-lab) MIT・合成教材で実測ではない。|
|[sorenxet](https://x.com/sorenxet/status/2138010641927434685)|20本：Blender・シェーダ・物理・世界生成・VFX・映像・圧縮。特にmeshoptimizer、Infinigen、Genesis/Rapierを別評価|[meshoptimizer](https://github.com/zeux/meshoptimizer) MIT、[Infinigen](https://github.com/princeton-vl/infinigen) BSD-3-Clause、[Genesis](https://github.com/Genesis-Embodied-AI/genesis-world)、[Rapier](https://github.com/dimforge/rapier)。物体ID/部品保持、性能、依存を検証。|
|[オープンソース研究所](https://x.com/opensourcelab9/status/2138042378799939666)|EL4CTEO Blender Skills：28スキル・45ヘッドレス道具。制作・動作・UV・材質・レンダリング・再読込の横断品質評価に最優先|[原本](https://github.com/EL4CTEO/blender-skills) MIT。Blender 5.2/5.3対応。現在のCloud 4.3.2と分離した試験環境が必要。上流の成績をLIVS実機結果にしない。|
|[The Money Badger](https://x.com/themoneybadger_/status/2138141195419451876)|15スキル：チャンク、LOD、非同期、地図、経路、保存、性能。全世界の状態保存・遠隔LODへの参考|[ゲーム開発スキル](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) と [OpenAI game-studio](https://github.com/openai/plugins/tree/main/plugins/game-studio)。Godot/UE/Unity固有手順は移植せず概念のみ。|
|[Claude Code Studio](https://x.com/claudecode_love/status/2138144803301061031)|Cinematic City：コードから街区、群衆、車、材質、光、カメラを生成する技法|[原本](https://github.com/Prithvi-Web/cinematic-city-blender) MITコード、他作者の構図再現はオリジナル街区へ変更。オフライン映像の生成実績はゲーム内自律都市や120FPSを証明しない。宣伝・フォローは不要。|
|[Beaver](https://x.com/beaver_0x/status/2136542494527750575)|20本：CAD・メッシュ修復・点群・画像から3D・プレビュー。FreeCAD/CadQuery/Manifold/trimesh/Open3DとBlenderの連携候補|[FreeCAD](https://github.com/FreeCAD/FreeCAD)、[CadQuery](https://github.com/CadQuery/cadquery)、[trimesh](https://github.com/mikedh/trimesh)、[Open3D](https://github.com/isl-org/Open3D)。生成重みとモデル権利別。TRELLIS初代は16GB GPUを要求、[公式条件](https://github.com/microsoft/TRELLIS)。|
|[Semichenko](https://x.com/semichenkko/status/2138012251198239139)|Blenderで視覚品質を反復改善。構図・材料・光・形状・連続フレームの比較を採用候補|投稿本文と引用先を特定。完全なワークフロー記事・再現原本は未確認。動画見た目は技術合格ではない。元のライセンス・作品を転用しない。|
|[Nexus](https://x.com/heynexushq/status/2137254463631155366)|11本：部品分離、精密モデリング、表面摩耗・劣化、レビュー。PartCrafter、Sculta、Material Maker、Dream Loopが候補|[PartCrafter](https://github.com/wgsxm/PartCrafter)、[Sculta](https://github.com/wrong-nebula/sculta)、[Dream Loop](https://github.com/achimala/dream-loop)。個別重み・CAD寸法・トポロジ・動作・視覚評価は別。物理摩耗を見た目だけで擬態しない。|
|[プロキシひかる](https://x.com/proxyhikaru/status/2138113561444679997)|Mundus Dev：風景・ロケーションのアイデアや背景参照。実体ワールドの代用不可|[公式](https://github.com/speridlabs/mundus-dev) Linux・NVIDIA 24GB、Gaussian splat中心。独自[ライセンス](https://github.com/speridlabs/mundus-dev/blob/main/LICENSE.md)、モデル組込・運用・商用条件あり、依存物も別。今の環境では実行未確認。|

## 全18基盤への適用（設計候補）
|基盤|活かせる技術・原理|合格させるもの／非代替|
|---|---|---|
|F01 ID・世界時間|Open-world保存指針、Zod相当の境界検査、既存SQLite|一意の世界・人物・物ID、時計と履歴の同一性。Web DBを権威にしない。|
|F02 イベント・保存|保存チェックリスト、チェックサム、Playwright（プレビューのみ）|保存再開、複数主体競合、分岐の再現。|
|F03 座標・空間|Recast、CAD、CesiumJS参照、チャンク・HLOD|世界座標・局所座標・地理の固定。見た目地形と物理地形の整合。|
|F04 物質・物体|Jolt、Manifold/CAD、trimesh、meshoptimizer、PartCrafter|部品ID/質量/寸法/接触/容器/移動・分解。視覚近似を物性に転用しない。|
|F05 身体・技能|Ajian、human-muscle-rig、gait-motion-lab、Tawawa、GNM|人体・動物個別の動作/接触/体格/疲労、運動学と力学の独立検査。実測なしを合格にしない。|
|F06 自然・資源|Infinigen、SceneAnything、材質、VFX、地形LOD|景観、植生、動植物、季節外観の制作候補。全球大気・流域・生態の物理は別。|
|F07 知覚・情報|GNM、Open3D、会話表現、i18next、映像検査|見える/聞こえると実際の知識、個別言語能力・翻訳を分離。|
|F08 操作・自律|Recast、Ajian、入力・状態機械・ゲームAIスキル|同じ世界で意思・自律・技能・身体を結ぶ。経路探索は意思決定ではない。|
|F09 権限・契約|保存・型検査パターン|土地・鍵・取引・権限のイベントを検証。外部素材では制度成立しない。|
|F10 在庫・供給|物体ID、CAD/包装、物流ルート、保存|有限在庫と物理量、時刻、納品・欠品。マップ生成は供給の保証でない。|
|F11 施設・建築|Cinematic City、CAD、Manifold、Infinigen、Blender QA|寸法・部品・出入口・屋内経路・施工・用途。|
|F12 設計・製造|FreeCAD、CadQuery、SolidCraft、Sculta、Manifold、MaterialX|設計/部品/材質・加工条件の実体・交換可否。|
|F13 交通・モビリティ|Jolt、Recast、CAD、Blenderモーション、Tracy|車両・道路・公共交通・輸送・乗降、接触は比較検証。|
|F14 関係・社会|ink・会話システム、状態保存|自律社会・履歴・組織・権限・文化は独自。台詞の分岐で置換しない。|
|F15 人生・仕事|Ajian、CAD、物体接触、ゲーム行動・保存|日常・職務・学校・生活のコア動作/結果/時間。|
|F16 作品・イベント|Blender、Cinematic City、FFmpeg/fframes、音声ツール、材質|映像・展示・芸術・スポーツの表現。権利のある素材のみ。|
|F17 描画・UI・入力|EL4CTEO、meshoptimizer、Tracy、LYGIA、three.js等の別プレビュー|独自エンジン、輸出入/ID/LOD/描画/FPS・Windows。|
|F18 規模・運用|チャンク/LOD/ストリーミング指針、Tracy、meshoptimizer|永続5億人と100クライアントの縮退・同期・計測。映像群衆は別。|

## 全32章の接続先
「候補は利用法の仮説、採用ではない」。名目上のデモやGitHubスター数は合格基準にしない。

|章|対象|適用する候補・使い道|
|---|---|---|
|01|日常生活|Ajian・物体接触・収納/配置・衣服・小物CAD・動作検査|
|02|住宅・拠点|SceneAnything、Cinematic City、CAD・部品/建具・材質・衝突・ナビ|
|03|家族・人間関係|身振り、表情、会話表現・履歴保存。関係の自律意思は独自|
|04|人生・成長|解剖モデル比較、体格リグ、年齢ごとのモーション、人生継承|
|05|健康・身体|人体構造、近似ソフト組織、歩行・補助具・接触。医療判断や実測を代替しない|
|06|学習・教育|教室CAD・作品制作・実験モーション・学習記録。能力成長は独自|
|07|仕事|道具、設備、動作・経路、CAD・業務の状態保存、作業QA|
|08|商業|店舗・商品バリエーション・棚・接触・材質・在庫ID|
|09|企業|工場・オフィス・設備設計、権限/資産記録。経営経済と法は別|
|10|研究・製品開発|CAD・Manifold・材料・比較レンダー・測定と試作|
|11|製造・資源・物流|機械・部品・物流拠点・地形・経路・物体の有限性|
|12|農林水産|Infinigen・地形/植生・施設/道具・動物リグ候補、気象・供給は独自|
|13|金融|状態検査・台帳/再開テスト。利率・税・制度は外部3D技術で決まらない|
|14|建築・都市|CAD・SceneAnything・Cinematic City・Procedural・LOD、実地形/都市の歴史固定|
|15|ファッション|Blender衣服・UV/材質・身体リグ、衣服支持/接触、動作時の破綻検査|
|16|家具・インテリア|CAD・Manifold、部品分離、材質、GLB、接触と可動機構（生活用途のみ）|
|17|乗り物|CAD・部品・材質/摩耗、Jolt比較、レンダー・操作の性能。交通物理は独自ゲート|
|18|音楽・芸術|楽器外観CAD・アニメ・映像制作/録画、原創/許諾音源のみ。音響物理は別|
|19|デジタル|UI・ローカライズ・Playwrightプレビュー、状態契約。サービスの世界権威は独自|
|20|イベント|会場CAD・群衆の表示・映像/光/音・保存。個別Livsの状態保持|
|21|スポーツ|歩行/走行/姿勢の比較、施設・動作・摩擦/接触/記録。競技能力の実測必要|
|22|交通・移動|Recast・交通ノード・車両CAD、Jolt比較・チャンク・Tracy|
|23|旅行・観光|景観生成参照、ホテル/観光地モデル、地図/ルート、履歴。背景と到達可能世界を分離|
|24|自然・アウトドア|Infinigen・地形/水/植生/光・物体接触、実環境の固有資源は独自|
|25|動物Liv共生|動物用骨格・種別の動作/表情、住処・物体・経路、動物の意思と生態は独自|
|26|娯楽・趣味|音楽/映像/アート・物体/施設・アニメーション、権利確認|
|27|組織|施設・会議の身体動作・会話・権限/履歴の保存。組織の意思は独自|
|28|行政・国家政治|都市施設・地理表示・データ契約/権限/資産/履歴。制度の物理・社会実態は独自|
|29|犯罪・司法・安全|架空ゲーム上の状態/権限/事件履歴、公共施設、非実用の視覚・対話。現実犯罪手順にしない|
|30|地域・環境|街区生成、施設/文化の地域差、自然と景観・LOD・資源制約|
|31|世界創作・人生|Procedural領域、世界分岐/保存、ID/LOD/自治・キャラ創作、既存177国の固定条件|
|32|装備・所持|架空ゲームの非機能的外観、有限物体ID/所有・収納・保管と視覚検査。現実の武器構造・運用の技術化は対象外|

## 18基盤・32章のための環境設計
- **CPU Cloud（基本）**：C++/Pythonテスト、数値解析、Jolt/Recast/Manifold/meshoptimizer/Tracyの比較、GLB QA、合成歩行教材、保存/再開。実測した今のクラウド環境はGPUデバイス/nvidia-smiなし、RAM約9.7GiB、Blender 4.3.2、Python 3.12.16、g++ 14.2。割当は構成で変わりうる。
- **制作Cloud（分離）**：Blender 5.3対応版を並設、ツール/バージョンを固定、元GLB/BLENDと派生隔離、静的検査→全フレーム→再読込→実W142。既存環境を上書きしない。GPUなしの描画はCPUレンダリングや小規模テスト。
- **GPU制作環境（別途要件確認）**：SceneAnythingやMundus/TRELLIS等の研究はモデル・API・VRAM・コスト・利用条件を事前確認。現行CloudにGPUをソフトで追加できない。Mundus24GB、TRELLIS初代16GBの公式条件を満たす計算機を選ぶ。生成結果は候補であり寸法・実体・権利を検証。外部有料計算は明示承認なしに契約しない。
- **製品実行環境（Windows等）**：GPU生成環境とユーザーが遊ぶ環境は別。出力資産を軽量化し、独自エンジンのID・保存・世界時計を主権とする。FPS/CPU/GPU/メモリの実測を省かない。
- **権利**：コードがMIT等でもキャラ・モデル・楽曲・データ・重み・依存は別。例：[Ajian NOTICE](https://github.com/Ajian-Motion/ajian-motion/blob/main/NOTICE.md)、[Tawawa](https://github.com/Cartelet0423/Tawawa_Engine)、[Mundus](https://github.com/speridlabs/mundus-dev/blob/main/LICENSE.md)、[元Gaussian Splatting研究実装](https://github.com/graphdeco-inria/gaussian-splatting/blob/main/LICENSE.md)の非商用研究条件。GitHubメタデータにNOASSERTION/Noneは自動承認しない。外部コードを無監査でインストール・実行しない。

## 現在地と検証の優先順
現在：工程03–04（R07完了、R08提案）。本研究は別レーン、全99不足の正式閉鎖0、既存125候補・限定3認定は変更しない。
1. 即時優先：EL4CTEOの分離試験環境、Ajianオリジナル骨格の動作、gait-motion-labの合成検算、human-muscle-rigの解剖照合。生活・仕事・スポーツ・動物専用リグへ共通化（人体データの動物流用不可）。
2. 物体/世界：同じR07家具66部品、GLB、原点、境界ルールでJolt接触・Manifold/meshoptimizer/Tracyを比較。ID/寸法/視覚/状態保持、保存・再開、性能を基準；既存エンジンは置換せず候補を分ける。
3. 早期プレビュー：カメラ固定で生活体験を連続動作として実際に確認。SceneAnything/Cinematic City/Infinigenの構築手法は独自の街区生成・物体データ化へ展開。実際のシーンでは位置・権限・時刻・供給・物体IDの整合を検証。
4. GPU候補は実行条件を満たした後、同じ入力/カメラ・複数視点・形状・部品分離・衝突用データ・権利・速度で比較。世界物理や社会制度を画像生成に置き換えない。
5. 自然・社会・経済・時間は、外部技術に頼る部分と自力研究が必要な部分を区別。18共通基盤の受入条件は変更しない。

[候補ソース台帳](REPOSITORY-REGISTER.json) は一次GitHub APIで存在と表記ライセンスを確認した90件の一覧。全コード・権利・計算の合格を意味しない。外部候補はR07に未混入。

### Codex Cloud公式仕様と区別
[公式Codex Cloud環境](https://learn.chatgpt.com/docs/environments/cloud-environments#vm-specifications)ではPro標準は4vCPU/16GiB RAM/32GiB disk。一般の設定機能は依存ソフトやネットワーク等の構築であり、GPU割当を選ぶ機能は公開仕様に記載なし。Enterpriseの大きなVM/カスタム仕様もGPU提供は未確認。今回実測したDot Cloudの9.7GiBとは別の環境である。GPUが必要な場合も開発指揮はCodex Cloudで、実計算のみ要件を満たす別インフラと連携する候補。費用やライセンス、GPUの実割当は別途確認する。PC性能のみを理由に技術を永久除外しない。
