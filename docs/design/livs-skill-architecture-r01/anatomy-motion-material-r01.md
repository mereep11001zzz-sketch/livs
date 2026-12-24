# T05・T13・T09｜人体構造、適応運動、材質/描画の候補 R01

09:37 JST 本人B：全要素で共通基準を守り、対象に応じて最適な技術を選択・検証する。すべての手法を毎回総当たりせず、採用原画・機能・データ契約・Cloud資源・必要な精度・ライセンスから候補を選び、小規模の比較で採否を決める。スキル/技術の自律改善と正式採用前のCloud実比較を保持。

## 技術の候補（外部依存未導入）
|候補・一次資料|利用する方法|制約|
|---|---|---|
|[OpenSim core](https://github.com/opensim-org/opensim-core)、[計測・IK・逆動力学](https://opensimconfluence.atlassian.net/wiki/spaces/OpenSim/pages/53089741/Tutorial%2B3%2B-%2BScaling%2C%2BInverse%2BKinematics%2C%2Band%2BInverse%2BDynamics)|個体寸法、分節質量、筋・腱・関節制約、マーカー登録、実際の運動に必要な関節の力/モーメントの比較|本体Apache2、NOTICE/依存及び研究者モデル/データは別。既成人体やモデルスケーリングをLIVS造形の代わりにしない。技術の独立小試験に限る|
|[Blender 4.3関節制約](https://docs.blender.org/manual/en/4.3/animation/armatures/posing/bone_constraints/introduction.html)、[IKソルバー](https://docs.blender.org/manual/ja/4.3/animation/constraints/tracking/ik_solver.html)|骨格定義・変形ボーン・操作リグの分離、個体別関節制約/先端位置姿勢・制約評価順を検証|制作原本だけのIKで実ゲームの力、接触、重心は証明できない。独自制御へ入力/出力を結び、実現版APIを確認する|
|[既存LIVS人工力学](../human-liv-motion-control-r01/README.md)、[MuJoCo 3.3.7 LICENSE](https://github.com/google-deepmind/mujoco/blob/3.3.7/LICENSE)|既存の非人体治具で実行した物理/接触比較を活かす。新規リヴの関節/支持/力不足を評価|Apache2、既存試験は限定治具のみ。ゲームエンジンとして依存しない。既存成果を再演するだけではなく人体の実原本と制御へ接続|
|[Pinocchio公式概要](https://github.com/stack-of-tasks/pinocchio/blob/devel/doc/Overview.md)|多関節剛体の運動/力学と微分、関節/重心の計算の独立比較|第三者のロボットや人体の完成データは流用しない。対象ライブラリと利用版/ライセンス/依存の確認、小試験後に採否。個体差や筋肉軟部、接触制御は別|
|[glTF 2.0仕様](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)|制作→独自描画のPBR metallic-roughnessデータ契約、色空間、接線法線と検査|コアPBRだけで皮下散乱・毛の反射を完全表現できるとしない。拡張やLIVS独自付属データ、実画面の対応を確認|
|[Filamentの描画理論](https://google.github.io/filament/Filament.html)、[材料仕様](https://google.github.io/filament/main/materials.html)|PBR基礎、物理光単位・異方性、皮下散乱・布繊維と艶の技術参考|Filamentのデザイン・完成物・外部レンダラーをゲーム基盤として採用しない。LIVS独自シェーダーで小さな素材を作り、同条件画像/数値と性能を独立検証する|

## スキル分担
- [livs-anatomical-variation](../../../.agents/skills/livs-anatomical-variation/SKILL.md) T05: 実寸・骨格/筋脂肪皮膚・成長/個体差。造形実行は既存有機形状・再構築/T02。
- [livs-adaptive-motion](../../../.agents/skills/livs-adaptive-motion/SKILL.md) T13: 身体/個性/目的から運動・具体的力/接触・技能に応じた差→結果。制作リグ/変形メッシュは既存production-meshと分担。
- [livs-material-shading](../../../.agents/skills/livs-material-shading/SKILL.md) T09: 原画の素材/光→Blenderノード→独自ランタイムの画面。形状批評はT03が別判定、布髪の物理は既存T07/T08/T16が担当する。

## 最初の証拠と合格
既存[体格](../human-liv-variation-quant-r02/README.md)・[筋腱](../human-liv-muscle-quant-r02/README.md)・[転送](../human-liv-transfer-contract-r01/README.md)の人工試験を基点に活用。同一条件のA/B比較で人体または非人体の独立検証から始める。体表の色、加齢/脂肪量/骨格/筋力、役割ごとの状態を保ち、原画・実寸・支持/質量収支・複数視点・静止/動き・実描画・保存復元の各証拠を分ける。先に身体の形状と物理を評価してから髪や服による外観の良さを判定。造形原本が未合格の段階で実ゲーム完成扱いをしない。Cloudでの起動・比較効果、GPU/実ゲームは未検証。課金も依存追加も行っていない。
