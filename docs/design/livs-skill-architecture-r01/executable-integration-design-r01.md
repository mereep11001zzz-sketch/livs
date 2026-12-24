# LIVS｜6つの実行スキル・技術・接続設計 R01
2026-12-24 17:57 JST 本人選択A。設計案。対象は[初回連動検証空間・CT01〜10](../human-liv-integration-r01/causal-test-space.md) と [現在の個体/身体/動作/生活設計](../human-liv-integration-r01/README.md)。既存作風B顔/体/肌＋A髪は不変。実装・ダウンロード・依存導入・Codex指示は再開しない。外部技術は候補、既存試験の根拠を再利用し、実物・独立評価・再現を通したものだけ採用。

## 1. 実際の不足（固定版を照合）
- 2026-12-24停止時の[非人体実行試験固定9eb4f93](https://github.com/mereep11001zzz-sketch/livs/tree/9eb4f93a706f9f8d79386a2b60eb40021540f62d/tools/cloud/shape_skills)：`generate.py` は極座標の半径と局所supportをseed付きで生成、`sculpt.py` は選択/固定境界・押引き・体積調整・Laplacian系平滑化・差分再現を実装。`tests/verify.py` が再実行の画像・原本を検証し、[匿名レビュー](https://github.com/mereep11001zzz-sketch/livs/blob/9eb4f93a706f9f8d79386a2b60eb40021540f62d/docs/design/livs-skill-architecture-r01/executable-r01/review/recheck.md)は局所支持の改善を報告。全人体は原点から1交点の星形曲面では表せないため、ここで得られた局所操作と制約処理を活かし、全身の骨格/部位接続・口/眼/関節などへ直接延長できるとは扱わない。最終索引・スキル入口と一部再現記録は停止時未コミット。回収を行う場合は最初の必要な作業として照合する。
- [独自エンジンのCMake](https://github.com/mereep11001zzz-sketch/livs/blob/df257d8c5c73d289dffaf4f42dc8c8a41362664c/engine/CMakeLists.txt) はC++17、既存 `main/world/renderer/asset`、Windowsではwin32/user32/gdi32。[world.hpp](https://github.com/mereep11001zzz-sketch/livs/blob/df257d8c5c73d289dffaf4f42dc8c8a41362664c/engine/src/world.hpp) の現行Worldは整数mmのx,z点位置と60Hz・移動刻み・簡易世界状態。これは身体力学/自律歩行の完成ではない。動作状態を描画に手動でつける方式でなく、新しい同一個体の身体/運動・保存契約を接続する必要がある。
- 既存[非人体力学R01](../human-liv-motion-control-r01/README.md) はMuJoCo 3.3.7で、寸法差による同目標の関節変化/力不足/届かない対照を検出した。これは独立参照試験であり全身動作やゲーム実行への依存は未確定。既存[組成](../human-liv-variation-quant-r02/README.md)、[筋腱](../human-liv-muscle-quant-r02/README.md) の根拠と人工実験を再利用し、数理試験を繰り返して人体合格を装わない。

## 2. 6能力の技術選択と具体的な入出力
以下の命名は共通責務を表す設計API例。既存のスキル本体を反復追加せず、実行スクリプトまたは独自エンジンのモジュールに紐付ける。

|能力|第一候補（理由）|インターフェースと出力|合格・失敗|
|---|---|---|---|
|個体生成 S2|既存Python/NumPyの制約付き生成と安定ID/seed、部位の局所フレームを延長。骨格グラフ→部位の長幅厚/支持点と筋/脂肪の体積配分→部位ごとの断面・連続表面を生成。固定M01座標を全身へ流用しない。|generate_individual(identity, traits, age, region_spec, seed, version) → Individual/BodyState＋基準骨格/支持グラフ、ロック/矛盾。個体の生来値・編集・状態は別。|CT01/02/P0〜3、未知の形/入力、同一seed再現・固定部位・連動・失敗拒否。星形治具のみの成功は人体成功としない。|
|解剖造形 S1|既存局所操作・支持/固定境界の差分保存を再利用。部位構造を連続曲面/共有境界で生成し、必要な局所制約に libigl のARAP・bounded biharmonic weights等を比較候補。BlenderのGrab/Multiresは編集・評価の参考、CLI/データAPIの可否を分ける。|build_surface(body_spec, anchors, shape_version) / edit(region, handle, target, lock) → 編集可能なメッシュ/局所対応・差分・検査。部位ごとの量感、接触境界、皮膚/独立構造ID。|体積・支持/境界・不意の交差/穴・非対象維持、未見入力、同一状態再現、四面/局所/断面と独立外観。大きな形の違いを全身一律スケールや既成人体流用で済ませない。|
|身体力学 BODY|自前のC++17共通データと解析的体節質量/重心/慣性。初期は骨/支持・筋肉/脂肪/その他の区画と簡易関節、実物由来の形状体積から質量計算。筋の力はPCSA・モーメントアーム・神経/技能・疲労の別入力を簡略化。MuJoCoで独立参照。|derive_body(BodyState, structure, physical_coefficients) → 各部位質量/重心/慣性、関節軸/範囲・力/トルク上限・接触形状・revision。皮膚描画と物理は同じrevision。|CT01/02/03、同体重組成差・体節比率差、収支/単位・回りの慣性と支持、力不足を実際の結果で確認。筋量から人格や力を直結しない。|
|目的動作 MOTION|まず既存MuJoCo 3.3.7を独立参照として使い、目標/足置き/支持と重心制御→制約付きIK→力制限付き追従制御→接触フィードバック。実行ライブラリ候補 Jolt Physics（C++17/剛体接触・関節制約・MIT）、必要時のみPinocchioの剛体系計算と比較。LIVS独自の目的/技能/経験・運動原語・状態管理をソルバと分離。|plan_motion(intent, perceived_affordance, body_revision, experience, environment) / step_motion(plan, physical_state, dt) → 実接触・関節状態・力/能力余裕、状態変化、成立/失敗/代替。|CT03〜06、既知/未見道具、力不足・届かない、坡/段/椅子、実際の接地/支持・入力による制御、映像と操作。カプセルの補間位置だけ、専用モーションだけ、力不足を無視する場合は不合格。|
|生活状態 LIFE|自前のイベント駆動状態更新と複数時間尺度。実際の活動・負荷・休息/栄養などのイベントから短期疲労、経験と長期組成を別更新。係数/倍率は設定・基準値と分け、既存の計測・人工試験を利用して仮の身体変化係数を校正。|apply_events(previous_state, activity_events, world_dt, tuning, revision) → 次のBodyState・原因・更新差分。変化対象のDerivedBodyと描画/制御の再生成トリガー。|CT06/07/08、同一保存点・同時間で運動vs休息、制御の実入力と次の結果、長期対照、二重イベント/古い体状態版、保存復帰。ゲームの仮係数を生体の確定値としない。|
|視覚修正 S3|既存の固定投影・距離画像/法線・局所差と修正/復帰。人体参考のRGB絵・髪/影には真の深度を期待しない。輪郭/ランドマーク/見える面・局所形を制約、必要時にSciPy least_squaresで限定ハンドル候補を推定（視覚合否は別）。|compare(reference_projection, visibility, body_mesh) → 修正対象ID・面/量感・方向/確信度・不変条件 → S1/S2限定操作 → accept_or_restore。|CT09：未使用方向と固定投影・元の形の維持、視覚と幾何を分ける。不確かな領域を決め打ち、原画から不可視部を唯一に復元、点一致だけで合格、数値をM01専用に手修正し続けるのは禁止。|

## 3. 外部技術の根拠と採否（候補、インストールなし）
- Blender 4.3.2制作：[Grab](https://docs.blender.org/manual/en/4.3/sculpt_paint/sculpting/brushes/grab.html)、[Elastic Deform](https://docs.blender.org/manual/en/4.3/sculpt_paint/sculpting/brushes/elastic_deform.html)、[Multires](https://docs.blender.org/manual/en/4.3/modeling/modifiers/generate/multiresolution.html)、[libigl geometry processing tutorial](https://libigl.github.io/tutorial/) は局所変形、拘束、曲面連動の技法候補。局所支点/トポロジーの対応が必要。Blenderのmorphやスキニングを解剖・個体生成そのものとはしない。既存Python/SciPy 1.17 [least_squares](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.optimize.least_squares.html) は制約付きフィットの候補。外部完成モデル、学習済み人体パラメータは使わない。
- **MuJoCo** 3.3.7 ([modeling](https://mujoco.readthedocs.io/en/3.3.7/modeling.html)、[XML API](https://mujoco.readthedocs.io/en/3.3.7/XMLreference.html))：既存人工力学試験の再利用。接触・力、動作制約を独立参照。研究用完成モデルをダウンロードせず独自の治具から比較。ゲーム本体への組込みを自動で決めない。
- **Jolt Physics** ([公式リポジトリ](https://github.com/jrouwe/JoltPhysics)、[設計](https://github.com/jrouwe/JoltPhysics/blob/master/Docs/Architecture.md)、[C++17条件](https://github.com/jrouwe/JoltPhysics/blob/master/Jolt/Jolt.cmake)) は本体ランタイムの剛体接触・関節制約バックエンドの優先評価候補。C++17とMITが現行エンジンと合わせやすい。ただしCharacter/CharacterVirtualのカプセル制御だけでは足裏・全身・筋力・個体差を証明しない。実際に必要な関節駆動/接触情報を得られるか、版/依存/ライセンス、CPU・Windowsビルド/再現と旧機能回帰で評価。採用を決定していない。
- **Pinocchio** ([公式概要](https://stack-of-tasks.github.io/pinocchio/index.html)) の剛体系順/逆動力学・重心/Jacobianは必要時の比較候補。まず小さな自前の共通数学/IKと既存MuJoCoを基準にし、不要な大規模依存をいきなり導入しない。数学の技法はデータと制御の権限を外部に委譲する意味ではない。
- 制作/参照計算と実行中の製品ライブラリは別。外部技術ごとに入手先、固定版、ライセンス/NOTICE・推移依存、実行可能環境、速度/品質、使用責務とLIVS所有データ、代替可否、未達を記録。最新バージョンの自動採用・無制限な外部モデル利用なし。

## 4. 独自エンジン内の接続設計と試験順
現行Worldのx,z点位置・簡易動作は旧回帰として保持。新しい共通個体/身体状態・運動・状態更新を独立モジュールとして追加し、既存UI/描画/入力/保存との境界を明確にする。実装時に任意の外部シミュレータの保存形式や内部IDを人生の正本にしない。3D位置/座標（軸・mm/mの換算）、個体ID＋身体状態版＋世界時刻/行動因果IDを統一。現行60Hzは初期の検証候補で数値精度/性能により物理サブステップを決める。描画更新、物理刻み、状態変化の更新は必要に応じ分離し、依存する派生データを同じrevisionで適用する。

- G1：停止したS1〜S3の既存成果/未コミット索引/スキル入口を回収・照合。固定の2組実証に関する実行/再現/退行の証拠を確定し、同じ試験を量産しない。
- G2：P0〜P3の合成仕様から簡易身体を生成。局所の対応・形状/体積と質量/物理量を確認し、参照の力学系で動作・支持を小さく比較。ここで全身の精密造形はしない。個体質量・骨節寸法・力の実値を比較。
- G3：C++17の独自基盤と物理バックエンド候補を隔離ビルドし、目的動作・状態更新を接続。平地・坂/段差・椅子・運搬・休息のうち依存する小規模試験から、実物操作と因果閉ループ（CT06等）を通す。既存のsmoke/render等の試験に回帰を追加する。非人体治具の解析精度を人体試遊品質に置き換えない。
- G4：同じ個体の意味・ID・状態契約と検証を保持して正式原画へ近づける。外見/動きの独立レビューと退行。髪衣服・表情や高精度身体構造は該当機能の後続検証。
- G5：同じ独自エンジンの実際の24×14m検証空間で自動比較/自由操作、診断表示、未見対象、保存再開、フレーム時間/メモリ/人数負荷、Windows実行、本人による操作体験。仕様、実行ファイル、比較図/必要実映像とログの対応。単体成功・実装・実機・正式採用を区別。
 
## 5. 未決・レビュー要点
各候補の採用は現時点で未決。特に本体の物理バックエンド、簡易身体の構造から体表・肌/支持・姿勢への接続、運動制御(歩幅/力/接触の目標関数と閾値)、状態更新係数・キャッシュ/LOD・実行時性能は実測が必要。実行前に対象・バージョン・必要入力・評価・失敗時復帰・次段への受渡しが揃うことを確認し、一度に全スキル/全人体を実装しない。新しい実装は本人の指示後。