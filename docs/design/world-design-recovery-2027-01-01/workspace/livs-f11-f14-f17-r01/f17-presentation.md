# F17 UI・入力・描画・音響・制作接続
## 責務
F17は描画・入力機器・カメラ・UI・言語表示/音声・編集原本取込の投影/提示。F01 ID/版、F02時刻/確定、F03座標、F04物/接触、F05身体・技能、F07認識/本人理解、F08意図/行為、F09権利、F10有限資源、F18広域同期/詳細化/性能予算を参照、世界正本の直接変更なし。独自C++ランタイム、Blender編集制作、GLB/glTF移送は別。既存作風B顔身体+A自然髪 4053205c293a2f15b85666ba6f0dcdbeffca5493 を維持。外観不合格を閉じない。
## 画面・入力・世界
普段は世界・リヴ中心、文脈操作/候補/実行中/確定/失敗理由（許可範囲のみ）、必要時に筋肉、重心、接地、疲労等詳細を開く。プレビュー/取消と実行/生成/支払を区別。現在時刻・過去ログ・未知を明記。F02 Command/Receipt/CommitEventを別実行せずF08に入力、権威結果で表示調整。クライアントが確定権威を得ない。画面遷移を必要条件/操作ID/受入と紐づけ、文字/色/字幕/カメラ揺れ/補助/割当は個別設定、世界状態は不変。
キーボード、ゲームパッド、車両対応ハンコン/ペダル等の時刻・押下/保持/解放/軸・デッドゾーン・設定版と切断を保持。F08 InputSampleCoreと個体lease/epoch照合、UI入力と世界操作を分離。表示FPSと行為発火を分け、能力差を意図的遅延にしない。反応時間は測定。視点は一/三人称、見回し・追従・ズーム/衝突・遮蔽、閲覧/編集カメラを区別。カメラで見えた他人の非許可秘密を知識化しない。感度、視点の具体値と応答閾値、車種操作は後続検証。
## 資産原本・取込・作風
Reference R01 0707cb6610192aa5a7be30f87ece9c109fac71bb REF01–08、作風・外形/多視点・内部/寸法/材質/個体差・動作・独立検査を維持。基本26方向（水平8・上8・下8・上/下真上）と対象別15°局所/断面/回転比較、人体202方向を縮減しない。原画/実資料・権利・観測/推定・形と照明/陰影を別。採用作風版、参照同一個体/姿勢/カメラ/寸法/投影、Blender原本と出力版・GLBのハッシュ、物理コライダ/接触、骨格/関節/変形、材質IDの表示と物性、LODの版/用途。装飾コピーと世界実体別。モデル形状、物理実寸、内部・接触/動作・自然な外観判定は別。
W131 EX01の非対称座標確認を継承：原点(100,0,80)、点(101,3,82)→ENU(1,2,3)→native(1,3,-2)、production→glTF(-x,z,y) det+1。EX01 E/U/N並替 parity−1は回転でない。単位・軸/手系・原点・親・接続・スケール・法線・材質・UV・アニメーションの対応をmanifestで検査。エクスポート→再読込を独立検版、採用前候補と正式版を分離。失敗時は旧版有効、世界にはF01/F02承認時点の変更として適用。F11/F12を含めて共通取込、架空装備は実物ID/表示/収納の抽象のみ。
## 音響と設定言語
F07の確定発話/受領/許可断片から操作リヴ自身を含む全可聴言語音声（会話・独り言・電話・ニュース・放送・案内）を各プレイヤー設定言語にする。声質/年齢/感情/話速/話し方/立場を保持、発話IDと本人能力・知識は不変。不可聴・非許可断片を補完しない、非言語音（動物/風/物体/機械）を台詞化しない。実ユーザー音と合成声を別、翻訳/録音/公開は個別同意、撤回以後反映。F03位置、F04素材/遮蔽、F05感覚、F06環境、F07許可境界を守る。環境音・接触音・車両施設音・会話案内・利用許可音素材に同一時刻参照、イベント音とUI音を区別。未対応/生成失敗/遅延は状態を明示、暫定字幕では全音声目標合格にしない。声/言語キャッシュは発話/断片版、受領者、可聴/権限、声/言語版ごと。
## 性能と検査
120 FPS目標・60等設定。120の名目8.33ms、60の16.67msは算術目標、実測ではない。品質/解像度/影/LOD/距離を変えて同一入力/確定tickで世界結果比較。平均・フレーム時間分布/低パーセンタイル、CPU/GPU/同期/ロード/メモリ、入力→可視反応/音声遅延/長時間動作、ハード/ドライバ/解像度・設定/場面/資産版を記録。閾値/対象ハード/遅延は実測で決める。W141/W142 CPU描画/2独立扉/権威tick/自律用事/保存再開/人工60/120 cadenceの限定証拠。実Win .exe、操作感/FPS・音声・人体・大規模世界未検証。W130 AUTH・G1–G5・WIN/PLAY/WORLD-SCALEを迂回しない。
## レコード候補
| 型 | 意味 |
|---|---|
| PresentationContext | player/Liv/lease/snapshot/rule版、locale、camera/quality/knowledge scope |
| UIProjection | view/subject/source版/候補→予測→確定/失敗、許可fields、receipt |
| InputProfile | device/設定版、mapping/deadzone/sensitivity/assist、有効時点とscope |
| InputBindingFrame | event/sequence/phase/value、F08入力参照、lease版、設定、取込時点 |
| CameraProjection | viewer/target/pose/frame、視点、FOV/zoom、衝突/遮蔽/揺れ/権限 |
| AccessibilityProfile | 文字/色/コントラスト・字幕・言語/揺れ/入力補助の版 |
| RenderProjection | snapshot/個体・資産・身体物理版、LOD/material/transform、表示のみ |
| AssetImportManifest | source/out hash・format/licence/provenance、参照/作風版、軸/単位/親、material/skeleton/collider対応、候補/検版状態 |
| AssetValidationRecord | 外観/形状/接続/物理/用途/性能の独立結果、条件・viewpack・独立証拠 |
| AcousticProjection | 音源/受領/時点・位置、知覚/許可、speech/environment/contact/UI、範囲 |
| VoiceRenderManifest | F07発話/受領/同意/許可断片、locale/voice版、状態、音声/字幕 |
| RuntimeMeasurement | build/ハード/解像度/config/assets/snapshot/trace、計測系列、FPS/遅延/memory、範囲/担当 |

追加の原本照合：W142固定 3fadb6a0b528159322c16410ca8af8971d62d94c w142-engine/README.md。旧native load_glb・CPU raster、2独立扉・標準入力/スクリプト共通60Hz world step、人工cadence 243/486描画（60/120相当の強制ループ、実FPSではない）、detail/描画なし/標準入力で状態と全trace同一、別プロセス再開一致。Author V2 45/45、独立90PASS/3unknown、sweep42 PASS、W141 SQLite10/10部分集合。球半径150mmの限定接触、全人体力学ではない。W131 GLB 2.02mとW141/W142 2.05mの扉高さは別規定で、正式高さ未決。Windows窓/OSキー操作・人体・全状態・経済/ネット未検証。
