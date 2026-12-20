# P2 試験計画と資料台帳

2026-12-19 JST。git ls-remote の対象枝 codex/hl-00-review は bb2e74f66a2e0e174a323995937794d650efd16d。後続なし。P1検証コード2f06969・証拠d2809c1を含む。既存の7aeee26のツリーは変更せず新規限定取得。P0・P1のファイル、既存試遊先とセーブを維持。r18・旧Minecraftを生成に使わない。

## P2.57b　体積の再配分と外層

[BF11〜13の資料と手順](contraction/allocation.md)。Holzbaur ほか（2007）の Table 2 は上腕筋の体積比の再検討に使用。外部モデル・論文図版の同梱なし。支持層の厚み、皮膚との間隔、近遠差を計測し、脂肪配分を含む体型の左右への影響を分離。筋量の妥当性と右腕は未達。

## P2.56c　左上腕筋の両端と筋量の配分

[BF10・BF11の台帳](contraction/humerus.md)。上腕骨に起始を設けて両端の固定を検算。Holzbaurほか（2007）のMRI研究は二頭筋との体積比を検査する根拠に使った。男女別の寸法の転用・外部素材の同梱なし。上腕筋の体積不足と配分の試算は未達として記録した。

## P2.55d　浅頭と深頭の停止面と起始

[BF8・BF9の台帳と再現手順](contraction/heads.md)。Leonelloほか、Maほか、Washington大学放射線科とUAMSの解剖表を参照。外部素材の同梱なし。肘側は簡略尺骨に対する二頭の面の固定を検算。上腕骨側は第一列の位置、隙間を測定し未達を記録した。

## P2.54b　左上腕筋の区間長と付着面

[BF6・BF7の台帳と再現手順](contraction/loadpath.md)。Pratscherほか（2005）の筋変形とMaほか（2010）の上腕筋停止部の計測を参照。外部データの同梱なし。安静時からの区間長と体積、尺骨との間隔を分離し、未達を記録した。

## P2.50f　頭蓋・顎と首

[資料と対応試験 CR1〜7](cranial/README.md)。OpenStax 2eの頭蓋底・矢状断・環椎の図と上位頸椎回旋研究の抄録から、左右の接合面、頭蓋と環椎の追従、軸椎の回旋を別々に検査。人体値の転写なし。口腔奥と喉のウェイト変更に伴い、鼻・口の簡略化、眼球・歯・舌の交差、毛根の投影と毛幹の体表交差を再測定。計測予算は前版から維持。

## P2.49b　脊柱・胸郭・肩甲骨の候補

[資料と試験 AX1〜4](axial/README.md)。OpenStax 2eの図7.20、7.23、7.25、7.32、8.4を参照。独立した骨格の編集用シーンと実行用候補を検査。配布中のP2.48aは維持。頭蓋・頸椎の接合は未達。

## P2.48a　股関節の表面と背面の検査

[参照台帳と手順 P48-A〜F](hip/README.md)。ポーズ空間の補正と隣接面の法線角を組み合わせ、画面・記録した三角形・動画を同じコマで比較。OpenStax 2eの頭蓋、脊柱、胸郭から判定箇所を分離し、[未修正の交差](evidence/hip48a/axial.csv)を記録した。資料からの素材同梱なし。[初回版](hip/initial/run.jsonl)は1体変更で予算を超えた。[改訂版](evidence/hip48a/audit.log)では予算を維持して18条件を再測定し、標準↔軽量の初回切替を追加した。

## P2.47 骨盤と股関節

[図・版・利用条件・試験 P47-A〜C](pelvis/README.md)。OpenStax 8.13の寛骨、StatPearlsの前面と内側区画、原著の付着部の図注を参照した。取得できていない図像を確認済みと扱わない。骨盤の支持部分を含めて交差検査を拡張し、[面積と隣接面の角度](evidence/pelvis47/folds.csv)も追跡。性能予算は前版から変更なし。

## P2.46 大腿の資料と検査

[出典・図番号・版・利用範囲と試験T1〜T3](thigh/README.md)を追加。Emaほかの男女別横断MRI、NLMの男性近位断面、OpenSimの筋経路は参照のみ。女性の取得画像が足部だった箇所を除外した。成人原本の筋区画・支持層と左右別の屈曲を変更し、[歩行の失敗](thigh/stride-before.csv)と[同じ384件](thigh/stride.csv)を記録。下の予算を変更せず、[同じ実機の18条件](evidence/thigh46/audit.log)を再測定した。

## 測定前の仮予算

Windows x64、RTX 2070 SUPER 8192 MiB、1152×648、垂直同期なし。フレーム間隔の中央値16.67 ms以下、p95 25 ms以下、1人の変更を含む最大50 ms以下を目標。作業セット上限1536 MiB、専用GPUメモリのプロセス使用量上限1024 MiB。計測器が取れない値は未測定。画像保存を止めて各条件の準備後に120フレーム以上取得する。近・遠、髪なし・あり、同人数で同形・異形、画面外の追加、1人だけ変更、同じ髪で透過方式を比較する。速さと外観は独立判定。

足裏は支持中のずれ±2 mm以内を仮基準とし、遊脚を分ける。固定小物は手より先にワールド位置と寸法を決める。親指と他指の実表面で反対側から接触、隙間±2 mm、保持・運搬・解放時の非追従を要求。表面の潰れと貫通は動画と座標で確認する。手首の近接は合格に使わない。

## 実物の参照範囲と権利

| 出典と版・箇所 | 設計と試験 | 利用区分 |
|---|---|---|
| [NLM Visible Human](https://www.nlm.nih.gov/research/visible/full_color_png.html) 男 a_vm1450、1675、1950、女 avf1067a、1588a | 胸郭横断の前後・左右と体表の厚さ、上腕と体側の間隙、男性の大腿断面を観察。男女の画像は同じ高さとは限らない。P2-01、H03〜06 | 標本の参照のみ。転載・平均化なし |
| [HRA 3D](https://humanatlas.io/3d-reference-library) [女性](https://cdn.humanatlas.io/digital-objects/ref-organ/pelvis-female/v1.3/assets/3d-vh-f-pelvis.glb)・[男性](https://cdn.humanatlas.io/digital-objects/ref-organ/pelvis-male/v1.3/assets/3d-vh-m-pelvis.glb) pelvis v1.3 | マニフェストとGLBのハッシュを照合。仙骨・腸骨・恥骨の別構造を参照し、骨盤と股関節を個別定義。P2-01、H03 | 標本ごとの参照のみ、同梱なし |
| [Z-Anatomy](https://github.com/Z-Anatomy/Models-of-human-anatomy/) Startup.blend 2023-05-02、男性。大胸筋胸肋部・三角筋肩甲棘部・中殿筋 | 付着部名と独立した筋束を照合。胸と肩、骨盤と大腿の経路を分離。P2-01、03 | CC BY-SA 4.0、例外素材あり。参照のみ。アドオン実行なし |
| [Human Base Meshes 1.3.0](https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.3.0.zip) Body Male - Stylized、Body Female - Stylized | 各12502頂点の外皮ケージを別々に使用。顔・耳・指の面構成を活用し、局所比率と体積、駆動、頭髪を別途設計。H02〜09 | **試作原本・ゲームに改変同梱**。Julien Kaspar、Blender Studio。各collectionのasset_data.licenseがCC0、READMEもCC0。別テキストのRain Rigは不使用。ZIP SHA-256 52f8784cac3a12e2f53156e61f921eff609bde0d15167b190ddd32130e346a80 |
| [MPFB2 TargetService](https://github.com/makehumancommunity/mpfb2/blob/232321450cb8f1090efb30dd70465c6749dc94d6/src/mpfb/services/targetservice.py) target stack とベイク処理 | 形態入力、表情、一時動作を別管理。H02〜09、P2-04 | ソースの参照のみ。コード・ターゲット不使用 |
| [OpenSim Rajagopal2016](https://github.com/opensim-org/opensim-models/tree/master/Models/Rajagopal) osim 40000、hip_r・glmed1_r P1/P2 | 骨盤と大腿の別基準に支点と筋端を置く。P2-03 | 参照のみ。モデルを転用せず、皮膚の根拠にしない |
| [D-FAUST](https://dfaust.is.tuebingen.mpg.de/) Bogoほか CVPR 2017 [原著](https://openaccess.thecvf.com/content_cvpr_2017/papers/Bogo_Dynamic_FAUST_Registering_CVPR_2017_paper.pdf) 図1・3・8 | 同じ頂点を動作中も追跡する。P2-03。スキャンとの数値対照は未実施 | 論文参照のみ。制限付きデータは取得・同梱しない |
| [Blender 4.5 Surface UV Map](https://docs.blender.org/manual/en/4.5/modeling/curves_new/properties.html) | 頭皮に対して根を保持し、頭部変形後に追従させる。P2-05 | マニュアル参照のみ |
| [Godot 4.5 StandardMaterial3D](https://docs.godotengine.org/ja/4.5/tutorials/3d/standard_material_3d.html) TransparencyとAlpha Antialiasing | 透過順、切り抜き、ハッシュの縁と負荷を同じ髪で検査。P2-05、06 | 公式文書参照のみ |
| [DOGWALK GodotFest 2025](https://media.ccc.de/v/godotfest2025-making-of-dogwalk-blender-studio-s-game-project) 14:50 Requirements、35:20 Export & Import | 公式配信の画面を確認。編集と出力を分けて再取込する。P2-06 | Blender Studio、CC BY 4.0、参照のみ |
| [Blender公式紹介](https://www.youtube.com/watch?v=qSR-qK2vRQY)、[Live Hair Retopology](https://studio.blender.org/training/stylized-character-workflow/live-hair-retopology/) | 公式プレーヤーを無音で目視。紹介00:33の頭蓋と00:51の眼周囲の面の流れを参照。[Snow公式配信](https://www.youtube.com/watch?v=7xMRyBHeDBo&t=4301s) 1:11:41の頭髪の大きな稜線と2:24:30の密な面の切替を確認。髪はシルエットと毛先を別検査。P2-01、05 | 参照先。動画の転載・再配布なし |

初回画面操作前にP0のcursors.pyで標準矢印とI字を白黒背景に実描画し、両方を確認した。[開始前](evidence/before.png)。次は男女の骨・筋束・支持層と外皮を作り、ゲーム内で髪を付ける前の四面を比較する。

### 追加資料と適用範囲

- H01 は[日本の小児の体節比に関する原著抄録 PMID 15799235](https://pubmed.ncbi.nlm.nih.gov/15799235/)の身長と座高を分ける調査方法を参照。1.24 mの計測用モデルは制作上の仮定で、年齢別の母集団値や医学的な基準に使えない。成人ケージの面接続を利用し、脚長、体幹、頭部と顔を別の区間に写像。成人の均等縮小を禁止する。
- H10 は[片側前腕の研究 PMID 34657765](https://pubmed.ncbi.nlm.nih.gov/34657765/)の対象と両側を分ける評価方法を参照。右前腕の自作末端と左手を別の駆動構造にする。義手や実在者の機能の再現は行わない。いずれも論文の参照のみで素材の転載はない。
- P2-03 は三角形と小物の投影を切り、両面の距離と支持面の通過を分ける。摩擦や接触圧の物理検証は別に残す。
- P2-03・H08の追加資料は[指腹の試験台帳](grip/README.md)に集約。平面接触の原著図1・2、Westling・Johansson 1984の抄録、Godot 4.5の骨姿勢採取仕様をそれぞれ面積、摩擦不足、変形後の頂点採取に適用。すべて参照のみ。ゲーム内の圧力定数は仮定であり、生体での物理検証は未実施。
- P2-05・06 は[追加台帳と実測](groom/README.md)と[再現手順](groom/REPRODUCE.md)を参照。Godot 4.5.1のCompatibility環境では旧Hashの5段階濃度試験が不成立。旧比較のHashを採用根拠から除き、P2.13でCutout・独自Dither・Blendの実機画像を再評価。
- P2-03・H07の[表情試験と資料](face/README.md)では、瞬き・顎運動・安静時の前歯の露出に関する原著抄録を参照。上まぶたと下まぶたの移動量、顎骨の回転と滑走、唇と歯の相対位置を検査した。口腔モデルは自作。P2.14で顔の変形後に全身、接触、髪を再検査。
- P2-02・H04〜H06は[体積・配分の検査](volume/README.md)。2015年の上腕と大腿のMRI研究の抄録を参照し、部位ごとに連続断面で前後幅を比較。男女の計測用の高さは各原本をもとに設定。体積差はゲーム内形状を検算するための量。
- H03・04・06とP2-03、05の[胸部・脇と髪の追加検査](thorax/README.md)。UCLA Radiologyの乳房解剖とStatPearlsの2023年の大胸筋の記述を参照し、胸壁から前方の組織の順、胸肋側と鎖骨側の筋経路、上腕側の追従を検査。外部の解剖図・動画・人体データはこの変更で追加同梱していない。
- P2-02〜04、H02・03の[体節・支点と周長の計測](measure/README.md)。前腕運動、身体計測とOpenSimの部位別スケール、Godotの骨・投影・JSONの仕様を参照した。体節交換と全高、到達拒否と指腹の接触を分けて判定。P2.20で失敗した再起動はP2.21で再検査した。
- P2-03・H02・H08は[手首と肘の測定](wrist/README.md)。ISBの関節座標系、日常動作の可動域を扱う原著抄録を参照。肘・手首・中指の付け根で作る角度、体表の辺長比と把持中の指腹の対向を別々に測定。P2.22では腕全体を比較するE視点とMの支点表示を追加した。参照資料は同梱していない。
- P2-03・06、H02・08の[肘と指の検査](elbow/README.md)。MohrとGleicherの肘の曲げと面の交差の図、Santelloらの手指の連動に関する抄録を参照。肘の断面積、隣接面の角度、辺の伸縮と指腹の接触を比較。P2.23ではBlenderで運搬姿勢を1 mm編集し、Godotで安静姿勢と別個体が変わらないことも調べた。新たな外部素材の同梱なし。
- P2-01〜03・06、H02〜05の[上腕と前腕の断面と経路](arm/README.md)。BCcampusの第2版、Unit 15の図14・15、表5・6の説明と以前の内部構造資料を参照し、前後の筋区画、骨に沿う経路と支持層の範囲を検査。参照のみ。P2.24では腕の断面表示を追加し、静止、姿勢、実機画面と体型の復元を区別して検査。姿勢中の組織同士の交差が未達。
- P2-01・03、H02・08の[肘の骨端と運搬中の検査](joint/README.md)。Clinical anatomy and biomechanics of the elbow（2021年）の図2・3周辺の記述を参照。上腕骨と前腕2骨の回転軸、骨端の接近と三角形の交差を分けて測定。P2.25では左肘の3本を実行ビルドで分けて描画し、動画の各フレームの骨端位置を記録した。参照のみ。
- P2-01・02・03・06、H02・04・05の[肩と脇の変形検査](shoulder/README.md)。Webbほかの肩のモデルの著者原稿、SIGGRAPH 2014の姿勢ごとの変形に関する講義資料を参照。肩側の筋経路、皮膚の辺の伸縮、前腕の支持と運搬時の干渉を区別した。図版・他者のデータと手法の実装コードの同梱なし。P2.26実機の12フレームの超過、P2.27の解放時の交差、P2.28の水平挙上の不足を記録。P2.29で肩と肘の位置から上腕の挙上角を実測する。
- P2-05・06、H07の[生え際・分け目と反射](locks/README.md)。ScheuermannのSIGGRAPH 2004講演資料1ページとGodot 4.5 spatial shader の light 節を参照。色の違う二つの反射を毛流れに沿ってずらす。図、映像、サンプルコードは同梱せず、編集曲線と実装は本試作で用意。P2.30は近遠の束の太さ、頭部の幅と奥行き・耳の変化、胸郭拡大、首振りと顔の動作、透過3方式と描画順を検査。
- P2-05・06 [毛束の中心と縁の分離](locks/coverage.md)。Godot 4.5のSpatial shader、4.5.1のGLES3シェーダーと描画処理の深度しきい値を参照。独自の描画処理を試作し6候補を比較。原文・外部コードの同梱なし。P2.31で4方式を同じ毛束で表示し、三角面を逆順にした影響と毛色画素の不足を測定。
- P2-01〜04・06、H08 [手と足の10項目](extremities/README.md)。StatPearls 2023年7月24日版の母指球と母指対立の記述を支点・掌の調整、Shuangほか（2024年）図1Dと手法の記述を後足と前足の別計測に使用。参照のみ。編集形状は従来の別々のCC0ケージと自作レイヤーを継続。中立補正・運搬と接地の再検査・非隣接面の交差と、組織や動きの自然さは分けて判定。
- P2-03・06、H09 [支持足の移動](gait/README.md)。Kovarほか、SCA 2002、図1の前足・後足の位置拘束を参照した検査。外部データ・図・実装の同梱なし。P2.32実機の足元カメラの頂点と歩行の前進量から復元した。
- P2-03・04・06、H09 [歩行と静止の姿勢制御](gait/README.md)。PM&R KnowledgeNow（2025年改訂）の支持期と遊脚期、Thompson（2002年）の歩行周期の用語、Chungほか（2010年）図1を参照。骨盤の移動と地面基準の胸郭の回転、歩き出し・停止・低い姿勢での左右接地を検査。記述の参照のみで、図や標本データの同梱なし。
- P2-02〜04・06、H10 [右前腕の専用形状](limb/README.md)。既存の専用原本とH08の接触試験をP2.33で組み合わせ、残った左手の運搬と復元、指の支点を確認。新規外部素材なし。
- P2-03・06 [解放時の構図](framing/README.md)。Godot 4.5のCamera3Dの正投影とunproject_positionを参照して床と頭頂の余白を予測し、実行版の画像で別に検査。API仕様の参照のみ。
- P2-01〜04・06、H08 [指の関節と手根骨](digits/README.md)。Mentzelほか（2011年）の英語抄録を開閉の順序と指ごとの連動比に、Lengerke・Was a bee（2013年版）の左手X線図A〜HとStatPearlsの説明を手根の二列と豆状骨の位置の検討に使用。手の造形と検査は自作。画像や論文の同梱なし。
- P2-01〜03・06、H08・H09 [足根・中足・趾骨と足底の支持層](foot/README.md)。Gray図269と290、StatPearlsの縦アーチ、Healthcare 2025の図1の説明と表2を参照し、骨の本数・配置、内外側の違い、前足5か所の支持層の比較を設定。内部形状は自作。外部素材の追加同梱なし。
- P2-01〜04・06、H08・H09 [足指の関節と蹴り出し](toes/README.md)。Malhotraほか（2016年）の指節と短趾屈筋の説明、Nawoczenskiほか（1999年）の抄録の歩行時と踵上げの比較を参照。足先と踵の接地時期を分け、指ごとの屈伸と接地中のずれを測定。論文や外部モデルの追加同梱なし。
- P2-01〜04・06、H02・H04・H09 [膝蓋骨・伸展機構と動作時の皮膚](knee/README.md)。Gray 1918年版図255・256の形、StatPearlsの付着、Nhaほか2008年図4とHamaiほか2013年図3〜5に関する結果記述から、下腿とは別の回転・内外移動と膝蓋靱帯の両端を設定。3次元回転、関節支点、内部同士・外皮との交差、中心の内外、皮膚の伸縮を別々に検査。図・論文は参照のみ。図の再配布、被験者データや外部モデルの同梱なし。
- P2-01・03・06、H02・H04・H09 [左右の膝の面積と伸縮](flex/README.md)。Wang・Liu 2025年の方法と図5に対応する結果記述を前後別の計測に、Linほか2017年の抄録を局所の伸縮位置の記録に適用。男性の走行や非荷重の値を女性や歩行の数値基準には使用しない。Godot 4.5のMeshInstance3Dで最終のシェイプの重みを取得し、実機記録から外皮を再計算。全て記述のみ参照。外部素材の追加なし。
- P2-01・02・03・06、H02・H04・H09 [膝の角度と切り口](flex/creases.md)。Müllerほか2006年図4とBridsonほか2003年図1から、辺の伸縮と隣接面の折れを分けて補正した。Godot 4.5 spatial shaderのモデル座標で、動く膝を基準に皮膚と骨の表示を揃えた。図や実装の同梱はない。
- P2-03、H08 [親指の対立と屈曲](thumb/README.md)。Bullock・Borràs・Dollar 2012年の第5頁を参照。親に対する合成回転、骨の方向がなす角度、指腹の接触方向を別々に測定。図と被験者データは同梱しない。
- P2-01・02・03・06、H08 [親指を曲げて小物に合わせる](thumb/drive.md)。上記のBullockほかの区別を親指基部と指節の長軸角度・局所回転の別表示に適用。Mentzelほかの動作順序は開閉の時系列の確認に使用。画面と記録の対応を実機の姿勢から検算。調整値は試作に固有。資料は参照のみ。
- P2-01・02・03・06、H02・H08・H10 [親指の支点と手首の見え方](axis/README.md)。Tang・Christophel・Li、ISB 2005年273頁の図2と図3に対応する本文・図説を参照。指先の向きと長軸まわりのねじれ、各関節の合成回転を分離し、末節の向きと接触面を確認。図版の抽出は未達。調整量は実測の人体値として扱わず、論文や数値データは同梱しない。
- P2-05・06 [毛束の流れと艶の検査 FL-1〜4](filaments/README.md)。Godot 4.5 の Mesh、ArrayMesh と空間シェーダーの頂点入力、Epic 4.27 の髪の縁と根・深さ・束の区別を参照。参照元、適用箇所、利用条件は同表。実行用のガイドは [独自生成](src/groom.py)。診断描画、Win64の鏡面反射の有無、近遠で共通の毛束の折れ角、4透過方式、頭を振ったときの交差、18条件の負荷を検査。写実感の評価は未達。
- P2-05・06 [毛束の隣接面検査 SR-1〜3](strips/README.md)。Bergouほか、Discrete Elastic Rods、ACM TOG 27(3)、2008年、著者版5頁の離散曲線に沿う回転とGodot 4.5のQuaternionを照合。幅方向の連続性を検査。論文・図は閲覧のみで同梱なし。
- P2-05・06 [肩に沿う長髪と複合動作 DP-1〜3](drape/README.md)。AMD GPUOpen、TressFX 4 simulation changes（2017年7月20日）の骨への固定と変形する体表との衝突に関する節を照合。安静時の最短距離、頭部変換、皮膚三角形との交差を別々に検査。参照のみ。記事、素材、実装の同梱なし。
