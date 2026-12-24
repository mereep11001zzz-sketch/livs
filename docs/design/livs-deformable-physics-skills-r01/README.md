# LIVS｜布・髪・柔軟物の物理と制作技術・OSS探索 R01
2026-12-24 08:52–08:57 JST 本人要望：衣服はクロスシミュレーション等のスキル、髪はしっかり物理演算、HumanoitのようなOSSや追加技術を活用したい。設計資料集のSA14/15・HD09/10・HL-F23/52–60と全要素の造形基準に接続する。**現在は技術選定/試験契約であり、外部依存を導入した、実物の物理演算を実装した、ゲームで動いた、という意味ではない。実ゲーム0/115。**
 
## 1. 原本とリアルタイム物理を分離
Blenderの原本は造形、型紙・縫合、布物性、毛根と曲線、静止形状、材質、ピン/支持、リグ、試着・ドレープ/ヘア動作を検証する。独自エンジンは同じ物性/接触/骨格/状態の契約を受け取り、実際のプレイで物理計算し、見た目、動き、フィット、ゲーム内効果を返す。キャッシュやキーフレームの再生は参照/限定LODとして扱い、新しい風・歩行・衝突等へ反応する実時間演算の証拠にはしない。GLBは一般的な表面/リグ/材質等の交換に使い、型紙・毛根/ガイド、布/毛の物性・拘束・現在状態はLIVS独自の付属データで保持。版・座標・単位・対応IDを照合する。すべての要素向けに共通の柔軟物インターフェースを検討し、毛皮・羽・草・葉/細枝・カーテン・旗などにも適切な制約を応用する。種/素材ごとの挙動や描画は独立。

## 2. 衣服と布の制作
- 実物の服を作るように、独立した型紙、縦横地の目、縫い代、縫い線/相手/向き、丈/襟/袖/ポケット、留め具、衣服の体積や身体とのゆとり、布厚・層を保持。密着する衣服と自由に揺れる裾・袖・スカート・コートは同じ剛体メッシュや同一のスキニングで代用しない。動作中の身体を縮めたり隠して貫通を合格扱いしない。成人基準は既決の男性パンツ・女性ブラ/パンツ、衣服の設計・年齢にふさわしい着衣の試験は別。
- 面密度、曲げ/伸張/圧縮/せん断、異方性、摩擦・減衰・厚さ、濡れ/乾燥、素材の変化、縫い目/弾性帯/留め具、着心地と運動制限の対応は別入力。数値は[既存布物性](../human-liv-cloth-quant-r02/README.md)の試験条件から校正し、Blenderスライダーの値を無条件にゲーム定数にしない。各素材の静的ドレープ、布同士・肌・物体への接触、折れ皺、膝/肘/股/肩の追従を動画と断面で検査。
- Blender 4.3.2のClassic Cloth・Pin・縫合・Collision・Self Collisionから始め、実行版が提供するAPIに限定。作業用の低解像物理メッシュと表示用高解像メッシュを分離し、表面対応/厚み・縫合保持を検証。試着と同じ型紙の保存・変更後の再生成、柄/地の目の連続、身体寸法や衣服のサイズが変わる検査。不合格状態・衝突の原因を記録し、最小の余裕で解決できない場合は型紙や層を修正する。

## 3. 髪の制作と物理
- 原画Aの細い自然な毛流れ、髪の分け目・生え際/つむじ・耳周辺・首/肩・毛先を原画と複数方向で確認。根のIDと位置、根の方向、毛長（弧長）、毛径/偏心率、静止曲率/ねじれ、密度・グループ、色区間/施術と自然の新生部分、櫛・濡れ/乾燥・風等を別管理。数値は[既存髪物性/毛根区間](../human-liv-hair-quant-r02/README.md)と照合。ガイド数と本数を混同しない。固定の大きな束を揺らすだけでは不合格。
- Blender Hair Curvesのガイド/フォロワー/根追従を利用。4.3の旧Particle Hair Dynamicsは動き比較の候補、新しいHair CurvesのDynamicsと同一と仮定しない。5.2/5.3用ノードや外部MCPのAPIは未確認。独自エンジンで入力動作・重力・慣性・空気/風・曲げ/長さ/ねじれ方向、頭/顔/肩/首/襟/帽子・衣服・他の毛との接触や摩擦を実際に反映する。
- 最初は少数のガイドで各材質・長さ・根・静止曲率を校正し、物理計算と補間して描画する毛を分ける。近距離・手で触れる場面は接触や揺れの誤差を抑えるよう精度を上げ、必要に応じ局所の詳細ガイドを追加。髪1本ずつの全頭物理を保証せず、視覚/接触の許容誤差と実測によって解像度選択。長髪、短髪、直毛/波状/強いカール、結び、湿り、染/脱色、カット前後、歩く・走る・振り向く・風・寝る・衣服との相互作用をケース別に証明。LOD移行で毛根ID/区間/髪型を消失させたり急に跳ねさせない。

## 4. 独自エンジン用の共通ソルバー候補
- CPUファーストのXPBD距離/曲げ/せん断と拘束のコンプライアンスを比較。布は面、髪は弾性曲線/ロッドとして異なる拘束・物性。接触厚さと摩擦、連続時間の衝突やサブステップ、自己衝突/相互衝突を別検査。有限時間刻みや反復数で誤差が残らない保証はないため、dt/解像度/反復変更に対する収束と見た目を比較する。XPBDは候補であり採用未確定。GPUのみに依存しない設計検証。実ゲームGPU対応はCPUで成立した同条件から別実測。
- [PositionBasedDynamics](https://github.com/InteractiveComputerGraphics/PositionBasedDynamics) のCPU向けソルバーとロッド/布等の制約、[Jolt](https://github.com/jrouwe/JoltPhysics) の独立C++の剛体/柔軟物（Soft Body）を比較候補。Jolt公式NotesのGPUヘアは現行のCPUのみのCodex Cloudで実行不可、髪との自己/相互接触は別実証。利用する場合もLIVSがデータ・物理契約・ゲーム/描画/状態を所有し他ゲームエンジンに由来しない。ライブラリの導入は未実施。小標準問題でCPU時間と精度、サイズ変化/摩擦/風/接触と保存復帰の合格を確認し、必要に応じCPUレンダーと計測→実GPUゲームの別ゲートへ。
- [XPBD原著](https://mmacklin.com/xpbd.pdf)、[Cosserat Rods研究](https://animation.rwth-aachen.de/publication/0550/)、[Discrete Elastic Rods](https://www.cs.columbia.edu/cg/rods/) を技術根拠。高い接触精度が必要なら [IPC Toolkit](https://github.com/ipc-sim/ipc-toolkit) の衝突検出等の部品や [libuipc](https://github.com/spiriMirror/libuipc) のGPU比較を候補とし、完全な実時間/非貫通を保証しない。衝突制約・摩擦・接触の数値を布と毛が同時にある状態で検査する。特に布の重ね着や髪・襟・帽子の双方の動き、椅子や寝具、速い動作を見て接触をすり抜けないことを確認。
- 固定物理刻み、世界時間とは独立のリアルな動作時間、実寸SI単位、CPU/GPUの相違、保存・LOD復帰と再初期化、長期状態と瞬間の物理状態の境界を定義。非常に遠いリヴは安価な状態/マクロ応答を使っても変化（毛の成長/衣服の濡れ等）を保持する。CPU実測とGPU実測は別。120fps目標時の全フレーム8.33msのうち柔軟物の割当は複数人数で測定後に確定。仮値を採用済みにしない。

## 5. OSS・スキルの候補台帳（ライセンスと優先順位）
[技術候補一覧](oss-candidates.csv) に追加。最優先の技術研究は Humanoit の原画/体格・髪/布編集方法、Blenderの制作物理、GarmentCodeの型紙手法、GroomLabのC++幹部、PBD/XPBD。次に独自原本での小規模動作検証を行い、制作原本のデータ契約が確定した後に独自エンジンへ渡す。GPU専用、ライセンス未確認、第三者キャラパッケージ・完成モデルは本制作に使用しない。技術だけ研究し、使う場合は版/SHAとコード/依存ごとの条件・NOTICE・実動作を再確認。費用がかかる外部サービス・利用規約同意やダウンロードは未実施。

## 6. Humanoit詳査
[固定版ソースレビュー](humanoit-source-review.md) を参照。公開された独自コード・制作手順を資産と切り離して活用。実行・インストール・MCP接続・画像生成・学習モデル使用は行っていない。現在の独自造形検証を破棄する必要はない。

## 7. 新しい専用スキルと合格証拠
[livs-cloth-tailoring](../../../.agents/skills/livs-cloth-tailoring/SKILL.md)、[livs-hair-groom-dynamics](../../../.agents/skills/livs-hair-groom-dynamics/SKILL.md)、[livs-deformable-physics](../../../.agents/skills/livs-deformable-physics/SKILL.md)。既存の造形/製品メッシュ、UI、行動スキルと接続。
[実物・ゲーム試験台帳](simulation-evals.csv) では入力、正常/境界/失敗条件、必要な静止/連続画像/動画と数値を列挙。各ケース同一の身体・布型紙・毛根/ガイドと同一ライト/カメラ、物理パラメーター一要素ずつ変更、独立プロセスで再現、実ゲーム中の計測・入力ログ・状態復元を別判定。物理演算を伴う証拠は生成画像だけでは不可。各素材/物理の設定や閾値は校正で決める。全項目未実施; 技術探索・スキルの保存まで。

## 09:34 JST｜独立Cloud途中結果の再取得と集計
[Blender原本の計算と再実行](https://github.com/mereep11001zzz-sketch/livs/blob/2015cc21eaef64d35dca21dc63f0eab2bf8e5e63/docs/design/livs-deformable-validation-r01/evidence/authoring.csv) 11ケース×61フレーム、合計671フレーム、ベイク読み直し/再生成の軌跡同一11/11。布の柔らかい円板の裾落ち40.85mmと硬い円板30.53mm、2層の最小Z間隔12.00mm（試験治具のみ）。接触無効対照は落下・髪の侵入が発生。髪ガイド/フォロワーの最小障害物間隔2.79mm、無効対照-35.34mm。これらは保存CSVの数値で、本番人体・衣服への適合や全自己衝突の証明ではない。
[独自C++17 XPBD実行台帳](https://github.com/mereep11001zzz-sketch/livs/blob/2015cc21eaef64d35dca21dc63f0eab2bf8e5e63/docs/design/livs-deformable-validation-r01/native/trials.csv) 39試行でfinite=1、途中入力分岐10件（同一開始状態から風・動き等を変更）、[再実行/途中復元](https://github.com/mereep11001zzz-sketch/livs/blob/2015cc21eaef64d35dca21dc63f0eab2bf8e5e63/docs/design/livs-deformable-validation-r01/native/restart.csv) 4/4状態一致。基準960Hzの最大伸長 Cloth4.79%/Hair1.07%、対照の障害物侵入94.85/41.96mm、基準の該当侵入0。60Hzの最大伸長は94.85%/79.48%で明確な刻み依存・不良。基準P95は物理刻み単体で布1.346ms（255点）/髪0.180ms（100点）、960Hz刻み・1個の試験治具でありゲーム1フレームの値ではない。60Hz/120fps全体の性能合格を主張しない。 [途中入力](https://github.com/mereep11001zzz-sketch/livs/blob/2015cc21eaef64d35dca21dc63f0eab2bf8e5e63/docs/design/livs-deformable-validation-r01/native/branches.csv)、[実行ログ](https://github.com/mereep11001zzz-sketch/livs/blob/2015cc21eaef64d35dca21dc63f0eab2bf8e5e63/docs/design/livs-deformable-validation-r01/native/run.log)、[再集計](interim-validation-audit.json)。連続接触/毛・布相互接触、実レンダー/動画と最終17件の判定は今回の保存点で未確認。ゲーム本体統合なし、柔軟物は検証中。

## 09:49 JST｜試験の実画像・動画と17件の範囲を照合
[17件の判定台帳](https://github.com/mereep11001zzz-sketch/livs/blob/91c7f24654bfed1fb94673357c6eab0dce838476/docs/design/livs-deformable-validation-r01/results-17.csv)：規定の観測1、部分8、付随計測1、未実施7。CP01の終端にも運動があるため静止・実物校正が残る。髪はBlender4.3.2のHair Curves表示とリボンCloth代理ガイドを分離し、4本のガイド+32本の描画毛（独立に全毛を解いていない）。CPUは近似曲げ/距離/球接触で、毛同士・布同士・毛と布の相互接触/真のねじりロッドは未実装。基準布の1/60秒間のCPU集計は120区間の6区間で16.667msを超過（[方法](https://github.com/mereep11001zzz-sketch/livs/blob/91c7f24654bfed1fb94673357c6eab0dce838476/docs/design/livs-deformable-validation-r01/methods.md)）。ゲーム性能を保証しない。自己交差を細分化条件でも検出。初期貫通した旧髪の3条件は棄却済み。
[実比較図（布）](https://github.com/mereep11001zzz-sketch/livs/blob/91c7f24654bfed1fb94673357c6eab0dce838476/docs/design/livs-deformable-validation-r01/media/03-layers.png)・[髪接触](https://github.com/mereep11001zzz-sketch/livs/blob/91c7f24654bfed1fb94673357c6eab0dce838476/docs/design/livs-deformable-validation-r01/media/06-hair-contact.png)・[CPU風](https://github.com/mereep11001zzz-sketch/livs/blob/91c7f24654bfed1fb94673357c6eab0dce838476/docs/design/livs-deformable-validation-r01/media/08-cpu-hair.png)・[六方向](https://github.com/mereep11001zzz-sketch/livs/blob/91c7f24654bfed1fb94673357c6eab0dce838476/docs/design/livs-deformable-validation-r01/media/11-views.png) を実際に取得/目視。[24.4秒無音動画](https://github.com/mereep11001zzz-sketch/livs/blob/91c7f24654bfed1fb94673357c6eab0dce838476/docs/design/livs-deformable-validation-r01/media/motion.mp4) を取得しGit blob/SHA256一致、1280×720・366フレーム全デコード、6場面の確認。全12図・779元レンダーは制作側ログ報告。[映像照合](visual-validation-r01.json)。利用可能な独立試料の動作証拠が得られたが、人体/ゲーム・品質の正式採用なし。HP04/DP01の中間時刻接触の追加試験はこの固定版には未確認。
